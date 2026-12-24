"""Main results table of the paper: ROUGE on the 40 frozen ACI-Bench test dialogues.

Scores the 240 saved notes (notes/final_outputs, notes/final_outputs_qwen35). No GPU needed.
The reference notes are downloaded from the
official ACI-Bench repository on the first run (eval/data/, git-ignored).

One row per system: mean, standard deviation and 95% CI (bootstrap over dialogues), and the
paired difference to the no-label baseline of the same model with its 95% CI. A difference is
called real only if that CI excludes 0. Bootstrap: 2,000 resamples, seed 0.

    python -m eval.main_table      ->  results/main_table.md, results/main_table.csv
"""
import csv
import json
import random
import statistics as st
from pathlib import Path

from rouge_score import rouge_scorer

from eval.role_eval import RAW, SPLITS, load

ROOT = Path(__file__).resolve().parent.parent
MODELS = [("Qwen2.5-7B-Instruct", "notes/final_outputs"), ("Qwen3.5-9B", "notes/final_outputs_qwen35")]
CONDITIONS = [("rolsuz", "no labels (baseline)"), ("rollu", "gold labels"), ("predicted", "predicted labels")]
METRICS = ("rouge1", "rouge2", "rougeL")
N_BOOT, SEED = 2000, 0


def boot_ci(values):
    """95% percentile CI of the mean, resampling dialogues."""
    rnd, k = random.Random(SEED), len(values)
    means = sorted(sum(values[rnd.randrange(k)] for _ in range(k)) / k for _ in range(N_BOOT))
    return means[int(0.025 * N_BOOT)], means[int(0.975 * N_BOOT)]


def references():
    load("test")  # downloads the CSV if it is missing
    with (RAW / f"{SPLITS['test']}.csv").open(encoding="utf-8", newline="") as f:
        return {r["encounter_id"]: r["note"] for r in csv.DictReader(f)}


def main():
    refs = references()
    scorer = rouge_scorer.RougeScorer(list(METRICS), use_stemmer=True)
    out = []
    for model, folder in MODELS:
        scores = {}
        for cond, _ in CONDITIONS:
            for did, ref in refs.items():
                note = json.loads((ROOT / folder / f"{did}_{cond}.json").read_text(encoding="utf-8"))
                s = scorer.score(ref, "\n".join(note.get(k, "") for k in "SOAP"))
                scores[cond, did] = {m: s[m].fmeasure for m in METRICS}
        for cond, name in CONDITIONS:
            row = {"model": model, "input": name, "n": len(refs)}
            for m in METRICS:
                v = [scores[cond, d][m] for d in refs]
                lo, hi = boot_ci(v)
                row |= {f"{m}_mean": st.mean(v), f"{m}_sd": st.stdev(v), f"{m}_lo": lo, f"{m}_hi": hi}
                if cond != "rolsuz":
                    diff = [scores[cond, d][m] - scores["rolsuz", d][m] for d in refs]
                    lo, hi = boot_ci(diff)
                    row |= {f"{m}_diff": st.mean(diff), f"{m}_diff_lo": lo, f"{m}_diff_hi": hi,
                            f"{m}_real": "yes" if lo > 0 or hi < 0 else "no"}
            out.append(row)

    fields = max(out, key=len).keys()
    with (ROOT / "results" / "main_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows({k: f"{v:.4f}" if isinstance(v, float) else v for k, v in r.items()} for r in out)

    lines = ["| Model | Input | R-1 mean ± sd [95% CI] | R-2 mean ± sd | R-L mean ± sd | R-1 difference [95% CI] | Real |",
             "|---|---|---|---|---|---|---|"]
    for r in out:
        d = (f"{r['rouge1_diff']:+.3f} [{r['rouge1_diff_lo']:+.3f}, {r['rouge1_diff_hi']:+.3f}] | {r['rouge1_real']}"
             if "rouge1_diff" in r else "baseline | –")
        lines.append(f"| {r['model']} | {r['input']} | {r['rouge1_mean']:.3f} ± {r['rouge1_sd']:.3f} "
                     f"[{r['rouge1_lo']:.3f}, {r['rouge1_hi']:.3f}] | {r['rouge2_mean']:.3f} ± {r['rouge2_sd']:.3f} | "
                     f"{r['rougeL_mean']:.3f} ± {r['rougeL_sd']:.3f} | {d} |")
    (ROOT / "results" / "main_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\nwritten: results/main_table.md, results/main_table.csv")


if __name__ == "__main__":
    main()
