"""BERTScore for the final note ablation (supplement to eval_final.py).

240 candidate notes (2 models x 40 dialogues x 3 conditions) against the 40 clinician
reference notes, backbone bert-base-uncased. Writes
    results/kisi3_final_bertscore.csv   one row per model, dialogue and condition
    results/kisi3_final_bertscore.md    means per model and condition + paired bootstrap

    python -m notes.eval_bertscore
"""

import csv
import glob
import json
import os
import random
import statistics as st

from notes.compare_notes import SECTIONS

MODELS = [("final_outputs",), ("final_outputs_qwen35",)]
CONDS = [("rollu", "Doctor/Patient labels (gold)"),
         ("rolsuz", "No speaker information"),
         ("predicted", "Doctor/Patient labels (predicted)")]
OUT = "results/kisi3_final_bertscore"


def bootstrap_ci(diffs, n=2000, seed=0):
    rnd = random.Random(seed)
    k = len(diffs)
    means = sorted(sum(diffs[rnd.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def main():
    refs = {}
    for p in sorted(glob.glob("roles/predicted/test/*.json")):
        d = json.load(open(p))
        refs[d["dialogue_id"]] = d["reference_note"]
    ids = sorted(refs)

    rows = []
    for (sub,) in MODELS:
        notes = {}
        for p in sorted(glob.glob(f"notes/{sub}/*.json")):
            n = json.load(open(p))
            notes[(n["dialogue_id"], n["condition"])] = n
        if not notes:
            continue
        model = next(iter(notes.values()))["model"]
        cands, rs, keys = [], [], []
        for did in ids:
            for cond, _ in CONDS:
                n = notes.get((did, cond))
                if n is None:
                    continue
                cands.append("\n".join(n.get(k, "") for k in SECTIONS))
                rs.append(refs[did])
                keys.append((did, cond))
        from bert_score import score

        P, R, F = score(cands, rs, model_type="bert-base-uncased", batch_size=16,
                        device="cpu", verbose=True)
        for (did, cond), p, r, f in zip(keys, P.tolist(), R.tolist(), F.tolist()):
            rows.append({"model": model, "dialogue_id": did, "condition": cond,
                         "precision": p, "recall": r, "f1": f})
        print("done", model, len(keys), flush=True)

    fields = ["model", "dialogue_id", "condition", "precision", "recall", "f1"]
    with open(OUT + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    by = {(r["model"], r["dialogue_id"], r["condition"]): r for r in rows}
    models = sorted({r["model"] for r in rows})
    L = ["# BERTScore, final note ablation", "",
         "bert-base-uncased; candidates are the concatenated S/O/A/P of each note, references are the "
         "clinician notes. Paired bootstrap over dialogues, 2,000 resamples, seed 0.", "",
         "| Model | Condition | n | Precision | Recall | F1 |", "|---|---|---|---|---|---|"]
    for m in models:
        for cond, _ in CONDS:
            rs = [by[(m, d, cond)] for d in ids if (m, d, cond) in by]
            if not rs:
                continue
            L.append(f"| {m} | {dict(CONDS)[cond]} | {len(rs)} | {st.mean(x['precision'] for x in rs):.4f} | "
                     f"{st.mean(x['recall'] for x in rs):.4f} | {st.mean(x['f1'] for x in rs):.4f} |")
    L += ["", "## Paired differences (F1)", "", "| Model | Contrast | Mean diff | 95% bootstrap CI |",
          "|---|---|---|---|"]
    for m in models:
        complete = [d for d in ids if all((m, d, c) in by for c, _ in CONDS)]
        for a, b in (("rollu", "rolsuz"), ("predicted", "rolsuz")):
            diffs = [by[(m, d, a)]["f1"] - by[(m, d, b)]["f1"] for d in complete]
            lo, hi = bootstrap_ci(diffs)
            L.append(f"| {m} | {a} - {b} | {st.mean(diffs):+.4f} | [{lo:+.4f}, {hi:+.4f}] |")
    open(OUT + ".md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
