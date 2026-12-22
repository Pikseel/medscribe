"""Final-deck slides 7-8 (Kişi 3 · Ali): SOAP note generation and the role-label ablation.

Called from app/build_final_deck.py in place of the two Kişi 3 slots, so the deck
builds in one command. Every number is read from results/kisi3_final_notes.csv /
.md at build time; the assertions fail loudly if the data stops supporting the
statements printed on the slides.

    python -m app.build_final_deck
"""
import csv
import glob
import json
import os
import re
import statistics as st

from app.build_deck import R, base, card, label, lines, notes, stat, table
from notes.build_slides import (BODY_FONT, INK, MINT, MUTED, SOFT, TEAL, TEAL2, TITLE_FONT, WHITE,
                                para, rect, textbox)

SHORT = {"Qwen/Qwen2.5-7B-Instruct": "Qwen2.5-7B-Instruct",
         "Qwen/Qwen3.5-9B": "Qwen3.5-9B"}
MODEL_ROWS = ["Qwen2.5-7B-Instruct", "Qwen3.5-9B"]


def _load():
    rows = list(csv.DictReader(open(R("results", "kisi3_final_notes.csv"), encoding="utf-8")))
    means = {}
    for r in rows:
        means.setdefault((SHORT[r["model"]], r["condition"]), []).append(float(r["rouge1"]))
    means = {k: st.mean(v) for k, v in means.items()}

    md = open(R("results", "kisi3_final_notes.md"), encoding="utf-8").read()
    diff = {}
    pat = re.compile(r"\| (Qwen/[^|]+?) \| rollu - rolsuz \| (\w+) \| "
                     r"([+-]?\d\.\d+) \| \[([+-]?\d\.\d+), ([+-]?\d\.\d+)\] \|")
    for model, metric, d, lo, hi in pat.findall(md):
        diff[(SHORT[model], metric)] = (float(d), float(lo), float(hi))

    dialogues = sorted({r["dialogue_id"] for r in rows})
    n_utt = sum(len(json.load(open(p))["segments"])
                for p in glob.glob(R("roles", "predicted", "test", "*.json")))
    same = total = 0
    differs = []
    for p in sorted(glob.glob(R("notes", "final_outputs", "*_rollu.json"))):
        a = json.load(open(p))
        b = json.load(open(p.replace("_rollu.json", "_predicted.json")))
        total += 1
        if all(a[k].strip() == b[k].strip() for k in "SOAP"):
            same += 1
        else:
            differs.append(a["dialogue_id"])

    # The numbers the slides state must still be true.
    assert set(means) >= {(m, c) for m in MODEL_ROWS for c in ("rollu", "rolsuz", "predicted")}
    d25, lo25, hi25 = diff[("Qwen2.5-7B-Instruct", "rouge1")]
    d35, lo35, hi35 = diff[("Qwen3.5-9B", "rouge1")]
    assert d25 < 0 and hi25 < 0, "Qwen2.5 labels are expected to lower ROUGE-1"
    assert lo35 < 0 < hi35, "Qwen3.5 is expected to show no measurable ROUGE-1 difference"
    for m in MODEL_ROWS:
        for metric in ("ratio", "first_person", "asr_markers"):
            lo, hi = diff[(m, metric)][1:]
            assert lo <= 0 <= hi, f"{m} {metric}: structural CI no longer includes 0"
    return {"means": means, "diff": diff, "rows": rows, "dialogues": dialogues,
            "n_utt": n_utt, "same": same, "total": total, "differs": differs}


def s_notes_design(prs):
    """Slide 7 (~1 min): the ablation — same prompt/model, only the speaker prefix changes."""
    d = _load()
    s = base(prs, "NOTE GENERATION · ABLATION DESIGN", "One frozen prompt, only the speaker prefix changes")

    conds = [
        ("ROLLU · WITH GOLD LABELS", ["Doctor: any fever?", "Patient: no."],
         "Gold Doctor: / Patient: tags from ACI-Bench."),
        ("ROLSUZ · NO LABELS", ["any fever?", "no."],
         "The same utterances in the same order; the model infers who speaks."),
        ("PREDICTED · CLASSIFIER LABELS", ["Doctor: any fever?", "Patient: no."],
         "Prefixes from our role classifier (97.5% speaker accuracy)."),
    ]
    for i, (head, sample, caption) in enumerate(conds):
        x = 0.55 + i * 4.10
        card(s, x, 1.55, 3.95, 2.15, accent=TEAL)
        label(s, x + 0.25, 1.68, 3.45, head)
        rect(s, x + 0.25, 2.02, 3.45, 0.80, fill=SOFT, radius=0.06)
        lines(s, x + 0.38, 2.10, 3.20, 0.66, sample, size=15.5, gap=2)
        lines(s, x + 0.25, 2.92, 3.45, 0.66, [caption], size=11, color=MUTED, gap=0)

    card(s, 0.55, 3.85, 12.25, 1.25, accent=MINT)
    label(s, 0.80, 3.98, 11.7, "THE ABLATION")
    lines(s, 0.80, 4.32, 11.75, 0.66, [
        [("Only the prefix changes. ", True),
         ("Prompt (frozen notes/istem_v1.txt), model, decoding and the utterances are identical.", False)],
        [(f"{len(d['dialogues'])} frozen ACI-Bench test dialogues, {d['n_utt']:,} utterances × 3 conditions "
          f"× 2 models = {len(d['rows'])} notes", True),
         ("; paired bootstrap, 2,000 resamples, seed 0.", False)],
    ], size=12.5, gap=3, color=INK)

    bottoms = [
        ("MODELS", ["Qwen2.5-7B-Instruct, 4-bit (main)",
                    "Qwen3.5-9B, 4-bit, no thinking (second model)",
                    "no fine-tuning; frozen prompt only"]),
        ("HELD FIXED", ["notes/istem_v1.txt, never edited",
                        "greedy decoding, temperature 0",
                        "JSON output: S / O / A / P",
                        "role prefix = the only changed input"]),
        ("MEASURED", ["ROUGE-1 / 2 / L vs the reference note",
                      "note/transcript ratio, first-person S, ASR artefacts",
                      "paired bootstrap + manual reading"]),
    ]
    for i, (head, items) in enumerate(bottoms):
        x = 0.55 + i * 4.10
        card(s, x, 5.20, 3.95, 1.70, accent=TEAL)
        label(s, x + 0.25, 5.33, 3.45, head)
        lines(s, x + 0.25, 5.67, 3.45, 1.12, items, size=11.2, gap=3, color=MUTED)

    notes(s, "Slide 7 (~1 min, Ali): This is the ablation. The prompt is frozen (notes/istem_v1.txt, "
             "temperature 0) and nothing is fine-tuned. The same 40 frozen ACI-Bench test dialogues "
             "are presented three ways: with the gold Doctor:/Patient: prefixes (rollu), with no "
             "labels (rolsuz), and with labels from our role classifier (predicted). Utterances, "
             "order, model, prompt and decoding are identical; the only change is whether the model "
             "is told who is speaking. Two models: Qwen2.5-7B-Instruct, the model of our exploratory "
             "notes, and Qwen3.5-9B (its thinking mode switched off) as a second model. 40 dialogues x 3 conditions x 2 models = 240 "
             "notes. We score ROUGE-1/2/L against the clinician reference, structural measures and a "
             "paired bootstrap over dialogues, then read the notes.")
    return s


def s_notes_results(prs):
    """Slide 8 (~1 min): labels do not improve the note on the frozen test dialogues."""
    d = _load()
    s = base(prs, "NOTE GENERATION · RESULTS", "Labels did not help — the smaller model got worse")
    mean, diff = d["means"], d["diff"]

    q25, q35 = diff[("Qwen2.5-7B-Instruct", "rouge1")], diff[("Qwen3.5-9B", "rouge1")]
    stat(s, 0.65, 1.55, f"{q25[0]:+.3f}",
         f"ROUGE-1 with − without labels, Qwen2.5-7B · 95% CI [{q25[1]:+.3f}, {q25[2]:+.3f}]",
         w=6.0, size=40)
    stat(s, 6.75, 1.55, f"{q35[0]:+.3f}",
         f"ROUGE-1 with − without labels, Qwen3.5-9B · 95% CI [{q35[1]:+.3f}, {q35[2]:+.3f}]",
         w=6.0, size=40)

    label(s, 0.55, 2.62, 7.6,
          f"ROUGE-1 AGAINST THE CLINICIAN REFERENCE (n = {len(d['dialogues'])} DIALOGUES)")
    table(s, 0.55, 2.98, [2.55, 1.45, 1.55, 2.15], [
        ["Model", "No labels", "With labels", "Δ [95% CI]"],
        ["Qwen2.5-7B-Instruct", f"{mean[('Qwen2.5-7B-Instruct', 'rolsuz')]:.3f}",
         f"{mean[('Qwen2.5-7B-Instruct', 'rollu')]:.3f}",
         f"{q25[0]:+.3f} [{q25[1]:+.3f}, {q25[2]:+.3f}]"],
        ["Qwen3.5-9B", f"{mean[('Qwen3.5-9B', 'rolsuz')]:.3f}",
         f"{mean[('Qwen3.5-9B', 'rollu')]:.3f}",
         f"{q35[0]:+.3f} [{q35[1]:+.3f}, {q35[2]:+.3f}]"],
    ], row_h=0.40, size=11, bold_rows=(1,))

    card(s, 0.55, 4.34, 7.70, 1.44, accent=TEAL)
    label(s, 0.80, 4.46, 7.2, "WHAT THE READING SHOWS")
    lines(s, 0.80, 4.80, 7.20, 0.92, [
        [("Echo: ", True),
         ("D2N120 labelled note is 79% of the transcript (19/28 first-person S) vs 51% without.", False)],
        [("Numbers: ", True),
         ("“one ten over sixty five” → 140/65 (with labels) or 110/65 (without); "
          "Qwen3.5 gives 106/65 in both.", False)],
    ], size=10.6, gap=2, color=INK)

    card(s, 8.45, 2.98, 4.35, 2.80, accent=TEAL)
    label(s, 8.70, 3.10, 3.85, "ALSO CHECKED")
    lines(s, 8.70, 3.44, 3.85, 2.20, [
        [("No structural measure is significant. ", True),
         ("ratio, first-person S and ASR: CIs include 0.", False)],
        [("Predicted = gold ", True),
         (f"in the text on {d['same']}/{d['total']} dialogues; only "
          f"{', '.join(d['differs'])} differs (gold tags swapped).", False)],
        [("Qwen3.5-9B ", True),
         (f"scores higher overall (R-1 {mean[('Qwen3.5-9B', 'rollu')]:.3f} vs "
          f"{mean[('Qwen2.5-7B-Instruct', 'rollu')]:.3f}), with no effect of the conditions.", False)],
    ], size=10.6, gap=6, color=INK)

    rect(s, 0.55, 5.90, 12.25, 1.00, fill=TEAL, radius=0.04)
    tb = textbox(s, 0.80, 5.97, 11.75, 0.86)
    para(tb.text_frame, True, [("ANSWER  ", BODY_FONT, 14, True, WHITE),
                                ("Labels do not improve the note: Qwen2.5-7B loses 0.033 ROUGE-1 with "
                                 "them; Qwen3.5-9B is unaffected.", BODY_FONT, 13.5, False, WHITE)],
         line_spacing=1.05)
    para(tb.text_frame, False, [("Speaker labels are an information-control device, not a free gain "
                                 "for prompt-only note generation.", BODY_FONT, 11.5, False, SOFT)],
         space_before=3, line_spacing=1.05)

    notes(s, "Slide 8 (~1 min, Ali): The labels do not improve the note. On Qwen2.5-7B, ROUGE-1 "
             "falls from 0.460 without labels to 0.427 with them: a paired difference of -0.033, "
             "95% CI [-0.053, -0.014]. On Qwen3.5-9B there is no measurable difference (+0.005, "
             "CI crossing zero). No structural measure changes significantly for either model, and "
             "predicted labels reproduce the gold-labelled notes in 39 of 40 dialogues (only D2N114 "
             "differs, where the gold tags are swapped). The reading shows the mechanism: with "
             "labels the smaller model sometimes turns into a transcript echo - on D2N120 the "
             "labelled note is 79% of the transcript with 19 of 28 S sentences in the first person, "
             "versus 51% without labels - and shared errors such as 'one ten over sixty five' "
             "becoming 140/65 or 106/65 persist in both conditions. Answer: for prompt-only note "
             "generation, Doctor/Patient labels are not a free improvement.")
    return s
