"""BERT vs TF-IDF role classifier on the frozen ACI-Bench test set (Person 2, final plan item).

Same splits, preprocessing, bootstrap and speaker-level decision as eval/role_eval.py:
    train = train.csv (67) · dev = valid.csv (20, measured only) · test = clinicalnlp_taskB_test1.csv (40, frozen)

Model: bert-base-uncased fine-tuned as a Doctor/Patient classifier on single utterances of the
train split. A speaker's whole text is far longer than BERT's 512-token limit, so the speaker
decision pools the utterance scores: mean P(Doctor) per speaker, higher mean = Doctor (exactly
one Doctor per encounter, same rule as tfidf_lr / utterance_model_speaker_mean).

Fixed hyper-parameters (no tuning on dev or test): max_len 128, batch 16, lr 2e-5, 2 epochs,
linear warm-up 10 %, weight decay 0.01. Three seeds (0, 1, 2); mean and each seed are reported.

The TF-IDF numbers are read from results/kisi4_role_eval.json (python -m eval.role_eval) so both
systems are compared on exactly the same encounters.

    roles/.venv/bin/pip install -r roles/requirements-bert.txt
    roles/.venv/bin/python -m eval.bert_role_eval          (GPU/MPS recommended; ~15 min on Apple M-series)

Writes results/kisi2_bert_role_eval.json and results/kisi2_bert_utterance_errors.csv (seed 0).
"""
import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.role_eval import SPLITS, boot_ci, category, load  # noqa: E402

MODEL_NAME = "bert-base-uncased"
MAX_LEN, BATCH, LR, EPOCHS, WARMUP, WD = 128, 16, 2e-5, 2, 0.1, 0.01
SEEDS = (0, 1, 2)
LABEL = {"Patient": 0, "Doctor": 1}


def device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def train(texts, labels, tok, seed, dev):
    set_seed(seed)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2).to(dev)
    order = list(range(len(texts)))
    loader = DataLoader(order, batch_size=BATCH, shuffle=True,
                        generator=torch.Generator().manual_seed(seed))
    no_decay = ("bias", "LayerNorm.weight")
    groups = [
        {"params": [p for n, p in model.named_parameters() if not any(k in n for k in no_decay)], "weight_decay": WD},
        {"params": [p for n, p in model.named_parameters() if any(k in n for k in no_decay)], "weight_decay": 0.0},
    ]
    opt = torch.optim.AdamW(groups, lr=LR)
    steps = EPOCHS * len(loader)
    sched = get_linear_schedule_with_warmup(opt, int(WARMUP * steps), steps)
    model.train()
    for epoch in range(EPOCHS):
        t0, total = time.time(), 0.0
        for idx in loader:
            idx = idx.tolist()
            enc = tok([texts[i] for i in idx], truncation=True, max_length=MAX_LEN,
                      padding=True, return_tensors="pt").to(dev)
            y = torch.tensor([labels[i] for i in idx], device=dev)
            loss = model(**enc, labels=y).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            total += loss.item()
        print(f"  seed {seed} epoch {epoch + 1}: loss {total / len(loader):.4f} ({time.time() - t0:.0f}s)", flush=True)
    return model


@torch.no_grad()
def p_doctor(model, tok, texts, dev):
    model.eval()
    out = []
    for i in range(0, len(texts), 64):
        enc = tok(texts[i:i + 64], truncation=True, max_length=MAX_LEN,
                  padding=True, return_tensors="pt").to(dev)
        out.extend(torch.softmax(model(**enc).logits.float(), -1)[:, 1].cpu().tolist())
    return out


def evaluate(encs, probs):
    """Utterance accuracy (encounter-cluster bootstrap) and speaker-level mean-pooled accuracy."""
    k, per_enc, enc_ok = 0, [], []
    for e in encs:
        p = probs[k:k + len(e["utts"])]
        k += len(e["utts"])
        per_enc.append([int((pp >= 0.5) == (r == "Doctor")) for pp, (r, _) in zip(p, e["utts"])])
        mean = {r: np.mean([pp for pp, (rr, _) in zip(p, e["utts"]) if rr == r]) for r in ("Doctor", "Patient")}
        enc_ok.append(int(mean["Doctor"] > mean["Patient"]))
    n_utt = sum(map(len, per_enc))
    return {
        "utterance": {"accuracy": sum(map(sum, per_enc)) / n_utt, "ci95": list(boot_ci(per_enc)), "n_utterances": n_utt},
        "speaker_mean": {"accuracy": sum(enc_ok) / len(enc_ok), "ci95": list(boot_ci(enc_ok)),
                         "n_encounters": len(enc_ok),
                         "errors": [e["id"] for e, c in zip(encs, enc_ok) if not c]},
    }


def main():
    dev = device()
    print("device:", dev)
    data = {s: load(s) for s in SPLITS}
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    x = [t for e in data["train"] for _, t in e["utts"]]
    y = [LABEL[r] for e in data["train"] for r, _ in e["utts"]]

    per_seed, err_rows = {}, []
    for seed in SEEDS:
        model = train(x, y, tok, seed, dev)
        per_seed[seed] = {}
        for split in ("dev", "test"):
            texts = [t for e in data[split] for _, t in e["utts"]]
            probs = p_doctor(model, tok, texts, dev)
            per_seed[seed][split] = evaluate(data[split], probs)
            if split == "test" and seed == SEEDS[0]:
                gold = [(e["id"], r, t) for e in data[split] for r, t in e["utts"]]
                for (eid, r, t), p in zip(gold, probs):
                    pred = "Doctor" if p >= 0.5 else "Patient"
                    if pred != r:
                        err_rows.append({"encounter": eid, "gold": r, "pred": pred, "p_doctor": round(p, 4),
                                         "words": len(t.split()), "category": category(t, r), "text": t})
        print(f"seed {seed}:", {s: {u: round(v["accuracy"], 4) for u, v in r.items()}
                                for s, r in per_seed[seed].items()}, flush=True)
        del model
        if dev.type == "mps":
            torch.mps.empty_cache()

    summary = {}
    for split in ("dev", "test"):
        summary[split] = {}
        for unit in ("utterance", "speaker_mean"):
            accs = [per_seed[s][split][unit]["accuracy"] for s in SEEDS]
            summary[split][unit] = {"mean": float(np.mean(accs)), "min": min(accs), "max": max(accs)}

    tfidf_path = ROOT / "results" / "kisi4_role_eval.json"
    tfidf = None
    if tfidf_path.exists():
        r = json.load(open(tfidf_path))["results"]
        tfidf = {"speaker_aggregated_tfidf_lr": r["tfidf_lr"],
                 "utterance_tfidf_lr": r["utterance_tfidf_lr"],
                 "utterance_tfidf_speaker_mean": r["utterance_model_speaker_mean"]}
        old_cats = Counter(row["category"] for row in csv.DictReader(open(ROOT / "results" / "kisi4_utterance_errors.csv")))
    out = {
        "model": MODEL_NAME, "device": str(dev),
        "hyperparameters": {"max_len": MAX_LEN, "batch": BATCH, "lr": LR, "epochs": EPOCHS,
                            "warmup": WARMUP, "weight_decay": WD, "seeds": list(SEEDS)},
        "train_utterances": len(x),
        "bert_per_seed": {str(s): v for s, v in per_seed.items()},
        "bert_summary": summary,
        "tfidf_reference": tfidf,
        "utterance_errors_test_seed0": {
            "bert_total": len(err_rows),
            "bert_by_category": dict(Counter(r["category"] for r in err_rows).most_common()),
            "tfidf_by_category": dict(old_cats.most_common()) if tfidf else None,
        },
    }
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results" / "kisi2_bert_role_eval.json", "w"), indent=2, ensure_ascii=False)
    with open(ROOT / "results" / "kisi2_bert_utterance_errors.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["encounter", "gold", "pred", "p_doctor", "words", "category", "text"])
        w.writeheader()
        w.writerows(err_rows)
    print(json.dumps(summary, indent=1))
    print(out["utterance_errors_test_seed0"])


if __name__ == "__main__":
    main()
