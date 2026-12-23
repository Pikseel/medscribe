"""Evaluate the final role-label ablation on the frozen note set (Person 3).

Inputs
    --notes-dir      one or more directories of notes. Each holds
                     {dialogue_id}_{condition}.json for conditions rollu / rolsuz / predicted.
                     Pass both the Qwen2.5 and the Qwen3.5 output directories to compare the
                     two models; the model label is read from each note's "model" field.
    --dialogues-dir  dialogue JSONs in the shared format; each must carry reference_note
                     (notes/data or roles/predicted/test)

Outputs
    results/kisi3_final_notes.md   tables + paired bootstrap (2,000 resamples, seed 0)
    results/kisi3_final_notes.csv  one row per model, dialogue and condition

Metrics
    ROUGE-1/2/L F-measure against the ACI-Bench reference note (automatically generated, then reviewed and revised by domain experts; rouge-score, stemmer).
    Structural measurements reused from notes.compare_notes: note/transcript char ratio,
    first-person S sentences, ASR artefacts, empty sections.

    python -m notes.eval_final                                   # final test set, both models if present
    python -m notes.eval_final --notes-dir notes/final_outputs_qwen35 --out /tmp/q35
    python -m notes.eval_final --notes-dir notes/outputs --dialogues-dir notes/data \
        --out results/kisi3_exploratory                          # the six exploratory notes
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
METRICS = ("rouge1", "rouge2", "rougeL", "ratio", "first_person", "asr_markers")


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
    ap.add_argument("--notes-dir", nargs="+", default=["notes/final_outputs"],
                    help="one or more note directories (default: the Qwen2.5 final run)")
    ap.add_argument("--dialogues-dir", default="roles/predicted/test")
    ap.add_argument("--out", default="results/kisi3_final_notes")
    args = ap.parse_args()
    if not os.path.isabs(args.dialogues_dir) and not os.path.isdir(args.dialogues_dir):
        args.dialogues_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                          args.dialogues_dir)

    dialogues = {}
    for path in sorted(glob.glob(os.path.join(args.dialogues_dir, "*.json"))):
        d = load(path)
        if d.get("reference_note") and d.get("segments"):
            dialogues[d["dialogue_id"]] = d

    rows, models = [], []
    for nd in args.notes_dir:
        if not os.path.isdir(nd):
            continue
        found = []
        for did in dialogues:
            for cond, _ in CONDITIONS:
                path = os.path.join(nd, f"{did}_{cond}.json")
                if os.path.exists(path):
                    found.append((did, cond, path))
        if not found:
            continue
        label = load(found[0][2]).get("model") or os.path.basename(os.path.abspath(nd))
        if label not in models:
            models.append(label)
        for did, cond, path in found:
            note = load(path)
            r = SCORE.score(dialogues[did]["reference_note"], note_text(note))
            m = metrics(note, dialogues[did])
            rows.append({"model": label, "dialogue_id": did, "condition": cond,
                         "rouge1": r["rouge1"].fmeasure, "rouge2": r["rouge2"].fmeasure,
                         "rougeL": r["rougeL"].fmeasure, **m})

    if not rows:
        raise SystemExit(f"no notes found in {args.notes_dir} for {len(dialogues)} dialogues")

    by = {(r["model"], r["dialogue_id"], r["condition"]): r for r in rows}
    plans = []
    for model in models:
        conds = [c for c, _ in CONDITIONS
                 if any(k[0] == model and k[2] == c for k in by)]
        complete = sorted({d for (m, d, _) in by if m == model and all((model, d, c) in by for c in conds)})
        plans.append((model, conds, complete))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    fields = ["model", "dialogue_id", "condition", "chars", "ratio", "s_sentences",
              "first_person", "asr_markers", "rouge1", "rouge2", "rougeL"]
    with open(args.out + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for model, conds, complete in plans:
            for d in complete:
                for c in conds:
                    r = dict(by[(model, d, c)])
                    w.writerow(r)

    L = ["# Final note ablation — with vs without speaker roles", "",
         f"Notes: {', '.join('`' + os.path.normpath(x) + '`' for x in args.notes_dir)} · "
         f"dialogues: `{os.path.normpath(args.dialogues_dir)}` · {len(dialogues)} dialogue files.", "",
         "ROUGE-1/2/L F-measure against the ACI-Bench reference note (automatically generated, then reviewed and revised by domain experts; rouge-score, stemmer). "
         "Ratio = note chars / transcript chars. Paired bootstrap over dialogues, 2,000 resamples, seed 0.", ""]

    L += ["## ROUGE by model and condition", "",
          "| Model | Condition | n | R-1 | R-2 | R-L | chars | ratio | S first person | ASR |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for model, conds, complete in plans:
        for c in conds:
            rs = [by[(model, d, c)] for d in complete]
            mean = lambda k: st.mean(x[k] for x in rs)  # noqa: E731
            L.append(f"| {model} | {dict(CONDITIONS)[c]} | {len(rs)} | {mean('rouge1'):.3f} | "
                     f"{mean('rouge2'):.3f} | {mean('rougeL'):.3f} | {mean('chars'):.0f} | "
                     f"{mean('ratio'):.0%} | {mean('first_person'):.1f}/{mean('s_sentences'):.1f} | "
                     f"{mean('asr_markers'):.1f} |")
    L.append("")

    L += ["## Paired differences (same dialogues)", "",
          "| Model | Contrast | Metric | Mean diff | 95% bootstrap CI |", "|---|---|---|---|---|"]
    for model, conds, complete in plans:
        contrasts = [("rollu", "rolsuz")]
        if "predicted" in conds:
            contrasts += [("predicted", "rolsuz"), ("rollu", "predicted")]
        for a, b in contrasts:
            for m in METRICS:
                diffs = [by[(model, d, a)][m] - by[(model, d, b)][m] for d in complete]
                lo, hi = bootstrap_ci(diffs)
                L.append(f"| {model} | {a} - {b} | {m} | {st.mean(diffs):+.3f} | [{lo:+.3f}, {hi:+.3f}] |")
    L.append("")

    L += ["## Per dialogue", "",
          "| Model | Dialogue | Condition | R-1 | R-2 | R-L | chars | ratio | 1st-person S | ASR |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for model, conds, complete in plans:
        for d in complete:
            for c in conds:
                r = by[(model, d, c)]
                L.append(f"| {model} | {d} | {c} | {r['rouge1']:.3f} | {r['rouge2']:.3f} | "
                         f"{r['rougeL']:.3f} | {r['chars']} | {r['ratio']:.0%} | "
                         f"{r['first_person']}/{r['s_sentences']} | {r['asr_markers']} |")
    L.append("")

    with open(args.out + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:len(L) - sum(len(c) * len(comp) for _, c, comp in plans) - 4]))
    print(f"yazıldı: {args.out}.md, {args.out}.csv")


if __name__ == "__main__":
    main()
