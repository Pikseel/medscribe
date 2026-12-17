"""Evaluate the final role-label ablation on the frozen note set (Person 3).

Inputs
    --notes-dir      one JSON note per dialogue and condition:
                     {dialogue_id}_{condition}.json, conditions rollu / rolsuz / predicted
    --dialogues-dir  dialogue JSONs in the shared format; each must carry reference_note
                     (notes/data or roles/predicted/test)

Outputs
    results/kisi3_final_notes.md   tables + paired bootstrap (2,000 resamples, seed 0)
    results/kisi3_final_notes.csv  one row per dialogue and condition

Metrics
    ROUGE-1/2/L F-measure against the clinician reference note (rouge-score, stemmer).
    Structural measurements reused from notes.compare_notes: note/transcript char ratio,
    first-person S sentences, ASR artefacts, empty sections.

    python -m notes.eval_final                                   # final test set
    python -m notes.eval_final --notes-dir notes/outputs --dialogues-dir notes/data \
        --out results/kisi3_exploratory                      # the six exploratory notes
"""

import argparse
import csv
import glob
import json
import os
import random
import statistics as st

from rouge_score import rouge_scorer

from notes.compare_notes import SECTIONS, metrics

CONDITIONS = [("rollu", "Doctor/Patient labels (gold)"),
              ("rolsuz", "No speaker information"),
              ("predicted", "Doctor/Patient labels (predicted)")]
SCORE = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def note_text(note):
    return "\n".join(note.get(k, "") for k in SECTIONS)


def bootstrap_ci(diffs, n=2000, seed=0):
    """Percentile 95% CI of the mean of paired differences (resample dialogues)."""
    rnd = random.Random(seed)
    k = len(diffs)
    means = sorted(sum(diffs[rnd.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes-dir", default="notes/final_outputs")
    ap.add_argument("--dialogues-dir", default="roles/predicted/test")
    ap.add_argument("--out", default="results/kisi3_final_notes")
    args = ap.parse_args()

    dialogues = {}
    for path in sorted(glob.glob(os.path.join(args.dialogues_dir, "*.json"))):
        d = load(path)
        if d.get("reference_note") and d.get("segments"):
            dialogues[d["dialogue_id"]] = d

    rows = []
    for did, d in dialogues.items():
        for cond, _ in CONDITIONS:
            path = os.path.join(args.notes_dir, f"{did}_{cond}.json")
            if not os.path.exists(path):
                continue
            note = load(path)
            r = SCORE.score(d["reference_note"], note_text(note))
            m = metrics(note, d)
            rows.append({"dialogue_id": did, "condition": cond,
                         "rouge1": r["rouge1"].fmeasure, "rouge2": r["rouge2"].fmeasure,
                         "rougeL": r["rougeL"].fmeasure, **m})

    if not rows:
        raise SystemExit(f"no notes found in {args.notes_dir} for {len(dialogues)} dialogues")

    conds = [c for c, _ in CONDITIONS if any(r["condition"] == c for r in rows)]
    # complete-case set: dialogues that have every available condition
    by_d = {}
    for r in rows:
        by_d.setdefault(r["dialogue_id"], {})[r["condition"]] = r
    complete = sorted(d for d, v in by_d.items() if all(c in v for c in conds))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    fields = ["dialogue_id", "condition", "chars", "ratio", "s_sentences", "first_person",
              "asr_markers", "rouge1", "rouge2", "rougeL"]
    with open(args.out + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for d in complete:
            for c in conds:
                r = dict(by_d[d][c])
                r["dialogue_id"] = d
                w.writerow(r)

    L = [f"# Final note ablation — with vs without speaker roles", "",
         f"Notes: `{args.notes_dir}` · dialogues: `{args.dialogues_dir}` · "
         f"{len(dialogues)} dialogue files, {len(complete)} with all of {', '.join(conds)}.", "",
         "ROUGE-1/2/L F-measure against the clinician reference note (rouge-score, stemmer). "
         "Ratio = note chars / transcript chars. Paired bootstrap over dialogues, 2,000 resamples, seed 0.", ""]

    L += ["## ROUGE by condition", "",
          "| Condition | n | R-1 | R-2 | R-L | chars | ratio | S first person | ASR |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c in conds:
        rs = [by_d[d][c] for d in complete]
        mean = lambda k: st.mean(x[k] for x in rs)  # noqa: E731
        L.append(f"| {dict(CONDITIONS)[c]} | {len(rs)} | {mean('rouge1'):.3f} | {mean('rouge2'):.3f} | "
                 f"{mean('rougeL'):.3f} | {mean('chars'):.0f} | {mean('ratio'):.0%} | "
                 f"{mean('first_person'):.1f}/{mean('s_sentences'):.1f} | {mean('asr_markers'):.1f} |")
    L.append("")

    L += ["## Paired differences (same dialogues)", "",
          "| Contrast | Metric | Mean diff | 95% bootstrap CI |", "|---|---|---|---|"]
    contrasts = [("rollu", "rolsuz")] + ([("predicted", "rolsuz"), ("rollu", "predicted")]
                                          if "predicted" in conds else [])
    for a, b in contrasts:
        for m in ("rouge1", "rouge2", "rougeL", "ratio", "first_person", "asr_markers"):
            diffs = [by_d[d][a][m] - by_d[d][b][m] for d in complete]
            lo, hi = bootstrap_ci(diffs)
            L.append(f"| {a} - {b} | {m} | {st.mean(diffs):+.3f} | [{lo:+.3f}, {hi:+.3f}] |")
    L.append("")

    L += ["## Per dialogue", "",
          "| Dialogue | Condition | R-1 | R-2 | R-L | chars | ratio | 1st-person S | ASR |",
          "|---|---|---|---|---|---|---|---|---|"]
    for d in complete:
        for c in conds:
            r = by_d[d][c]
            L.append(f"| {d} | {c} | {r['rouge1']:.3f} | {r['rouge2']:.3f} | {r['rougeL']:.3f} | "
                     f"{r['chars']} | {r['ratio']:.0%} | {r['first_person']}/{r['s_sentences']} | "
                     f"{r['asr_markers']} |")
    L.append("")

    with open(args.out + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:len(L) - len(complete) * len(conds) - 4]))
    print(f"yazıldı: {args.out}.md, {args.out}.csv")


if __name__ == "__main__":
    main()
