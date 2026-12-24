"""Figures 2 and 3 of the paper, drawn from the results files. Run from the repository root:

    python paper/make_figures.py        (needs matplotlib)
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 8, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, GREY = "#1f5f8b", "#c8642d", "#777777"


def differences():
    rows = list(csv.DictReader((ROOT / "results" / "kisi3_final_notes.csv").open(encoding="utf-8")))
    fig, axes = plt.subplots(2, 1, figsize=(3.45, 2.9), sharex=True, sharey=True)
    for ax, key, name in zip(axes, ("Qwen2.5", "Qwen3.5"), ("Qwen2.5-7B", "Qwen3.5-9B")):
        s = {(r["dialogue_id"], r["condition"]): float(r["rouge1"]) for r in rows if key in r["model"]}
        v = sorted(s[d, "predicted"] - s[d, "rolsuz"] for d in {k[0] for k in s})
        ax.bar(range(1, len(v) + 1), v, color=[ORANGE if x < 0 else BLUE for x in v], width=0.8)
        ax.axhline(0, color="black", lw=0.6)
        ax.set_title(f"{name}: lower with labels in {sum(x < 0 for x in v)} of {len(v)} dialogues", fontsize=8, loc="left")
        ax.set_ylabel("ROUGE-1 diff.")
    axes[1].set_xlabel("Test dialogues, sorted by difference")
    fig.tight_layout(pad=0.4)
    fig.savefig(HERE / "figures" / "differences.pdf")


def length():
    b = json.loads((ROOT / "results" / "kisi2_primock_role_eval.json").read_text())["B2_first_utterances"]
    ks = sorted(b, key=lambda k: int(k.split("_")[0]))
    x, y = [k.split("_")[0] for k in ks], [100 * b[k]["accuracy"] for k in ks]
    err = [[y[i] - 100 * b[k]["ci95"][0] for i, k in enumerate(ks)], [100 * b[k]["ci95"][1] - y[i] for i, k in enumerate(ks)]]
    fig, ax = plt.subplots(figsize=(3.45, 1.9))
    ax.errorbar(x, y, yerr=err, fmt="o-", color=BLUE, ecolor=GREY, capsize=2.5, lw=1.2, ms=4)
    for i, v in enumerate(y):
        ax.annotate(f"{v:.1f}", (i, v), textcoords="offset points", xytext=(7, -9), fontsize=7)
    ax.set_ylim(25, 105)
    ax.set_xlim(-0.3, len(x) - 0.55)
    ax.set_xlabel("Utterances kept from the start")
    ax.set_ylabel("Doctor found (%)")
    fig.tight_layout(pad=0.4)
    fig.savefig(HERE / "figures" / "length.pdf")


if __name__ == "__main__":
    differences()
    length()
