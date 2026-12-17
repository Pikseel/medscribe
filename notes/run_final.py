"""Final role-label ablation on the 40 frozen test dialogues, for one model.

Same frozen prompt (notes/istem_v1.txt), same transcripts, same conditions as the
exploratory run; only the model changes. Two models:

    qwen2.5   Qwen/Qwen2.5-7B-Instruct   (the model of the six exploratory notes)
    qwen3.5   Qwen/Qwen3.5-9B           (latest Qwen generation that fits a T4 in 4-bit;
                                          text-only path, thinking disabled)

Conditions per dialogue:
    rollu      gold Doctor/Patient labels      (role_field = "gold_role")
    rolsuz     no speaker labels               (role_field = None)
    predicted  labels from the role classifier (role_field = "role")

On Colab (T4):
    !python -m notes.run_final --model qwen2.5
    !python -m notes.run_final --model qwen3.5
Each call loads the model, writes every missing note to disk, then exits (so the
GPU memory is freed before the next model). Re-running skips existing notes.
"""

import argparse
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

MODELS = {
    "qwen2.5": {"repo": "Qwen/Qwen2.5-7B-Instruct", "thinking": None,
                "out": os.path.join(HERE, "final_outputs")},
    "qwen3.5": {"repo": "Qwen/Qwen3.5-9B", "thinking": False,
                "out": os.path.join(HERE, "final_outputs_qwen35")},
}
CONDITIONS = [("rollu", "gold_role"), ("rolsuz", None), ("predicted", "role")]

MAX_NEW_TOKENS = 1500       # same budget as the exploratory run
RETRY_MAX_NEW_TOKENS = 2500


def load_model(repo, key):
    import torch
    from transformers import AutoTokenizer, BitsAndBytesConfig

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,   # the T4 does not support bf16
        bnb_4bit_use_double_quant=True,
    )
    tok = AutoTokenizer.from_pretrained(repo)
    if key == "qwen3.5":
        from transformers import Qwen3_5ForCausalLM as ModelClass
    else:
        from transformers import AutoModelForCausalLM as ModelClass
    model = ModelClass.from_pretrained(repo, quantization_config=bnb, device_map="auto",
                                       dtype=torch.float16)
    model.eval()
    return model, tok


def chat(model, tok, messages, thinking, max_new_tokens):
    import torch

    kwargs = {"tokenize": False, "add_generation_prompt": True}
    if thinking is not None:                    # Qwen3.5 thinks by default; we turn it off
        kwargs["enable_thinking"] = thinking
    text = tok.apply_chat_template(messages, **kwargs)
    inputs = tok(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,                    # temperature 0
            pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
        )
    new_tokens = out[0][inputs["input_ids"].shape[1]:]
    return tok.decode(new_tokens, skip_special_tokens=True)


def make_note(dialogue, condition, repo, model, tok, thinking):
    """Same flow as notes.generate_note.generate_note, for a configurable model."""
    from notes.generate_note import (RETRY_INSTRUCTION, build_messages, parse_note)

    role_field = dict(CONDITIONS).get(condition, condition)
    messages = build_messages(dialogue, role_field)
    try:
        soap = parse_note(chat(model, tok, messages, thinking, MAX_NEW_TOKENS))
    except (json.JSONDecodeError, ValueError) as first:
        retry = messages + [{"role": "user", "content": RETRY_INSTRUCTION}]
        try:
            soap = parse_note(chat(model, tok, retry, thinking, RETRY_MAX_NEW_TOKENS))
        except (json.JSONDecodeError, ValueError) as second:
            raise ValueError(
                f"{dialogue['dialogue_id']} ({condition}): invalid JSON twice. "
                f"First error: {first}") from second
    note = {"dialogue_id": dialogue["dialogue_id"], "condition": condition,
            "model": repo}
    note.update(soap)
    return note


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=sorted(MODELS), default="qwen2.5")
    ap.add_argument("--conditions", default="rollu,rolsuz,predicted",
                    help="comma-separated subset of rollu,rolsuz,predicted")
    ap.add_argument("--dialogues", default=os.path.join(ROOT, "roles", "predicted", "test"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0, help="first N dialogues only (smoke test)")
    ap.add_argument("--force", action="store_true", help="regenerate existing notes")
    a = ap.parse_args()

    cfg = MODELS[a.model]
    repo, thinking = cfg["repo"], cfg["thinking"]
    out_dir = a.out or cfg["out"]
    conditions = [c.strip() for c in a.conditions.split(",") if c.strip()]
    for c in conditions:
        if c not in dict(CONDITIONS):
            raise SystemExit(f"unknown condition: {c}")

    files = sorted(glob.glob(os.path.join(a.dialogues, "*.json")))
    if a.limit:
        files = files[:a.limit]
    os.makedirs(out_dir, exist_ok=True)

    print(f"model: {repo} | 4-bit nf4 | thinking={thinking} | conditions: {conditions}")
    print(f"{len(files)} dialogues x {len(conditions)} conditions = {len(files) * len(conditions)} notes -> {out_dir}",
          flush=True)

    model, tok = load_model(repo, a.model)
    import torch
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0),
              f"| allocated {torch.cuda.memory_allocated() / 2**30:.1f} GB"
              f" / total {torch.cuda.get_device_properties(0).total_memory / 2**30:.1f} GB", flush=True)

    done = skipped = failed = 0
    t_start = time.time()
    for path in files:
        with open(path, encoding="utf-8") as f:
            dialogue = json.load(f)
        for cond in conditions:
            out = os.path.join(out_dir, f"{dialogue['dialogue_id']}_{cond}.json")
            if os.path.exists(out) and not a.force:
                skipped += 1
                continue
            t0 = time.time()
            try:
                note = make_note(dialogue, cond, repo, model, tok, thinking)
            except Exception as e:                      # noqa: BLE001
                failed += 1
                print(f"FAILED {out}: {e}", flush=True)
                continue
            with open(out, "w", encoding="utf-8") as f:
                json.dump(note, f, ensure_ascii=False, indent=2)
            done += 1
            print(f"{out}  S{len(note['S'])} O{len(note['O'])} A{len(note['A'])} P{len(note['P'])}  "
                  f"{time.time() - t0:.0f}s  (elapsed {(time.time() - t_start) / 60:.1f} min)", flush=True)

    print(f"done: {done} new, {skipped} skipped, {failed} failed | total {len(files) * len(conditions)}")
    if failed:
        print("Re-run the same command: only missing notes are generated.")
        sys.exit(1)


if __name__ == "__main__":
    main()
