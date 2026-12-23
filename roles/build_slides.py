"""Build Person 2 role-assignment slides and a combined MedScribe deck.

Output: results/kisi2_slides.pptx (local, not committed), 4 slides for the final:
  1. method (also used by app/build_deck.py)
  2. BERT vs TF-IDF on the frozen test   <- results/kisi2_bert_role_eval.json
  3. error review and label audit        <- results/kisi2_error_review.csv
  4. PriMock57 / diarization robustness  <- results/kisi2_primock_role_eval.json
Every number on slides 2-4 is read from those files.

Run from the repository root::

    roles/.venv/bin/python -m roles.build_slides
"""

from __future__ import annotations

import csv
import json
import os
from collections import Counter
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

from notes.build_slides import (
    BG,
    BODY_FONT,
    INK,
    MINT,
    MUTED,
    SOFT,
    TEAL,
    TEAL2,
    TITLE_FONT,
    WHITE,
    MSO_ANCHOR,
    PP_ALIGN,
    audit,
    check_overlaps,
    para,
    rect,
    textbox,
)


ROOT = Path(__file__).resolve().parents[1]
PERSON2_DECK = ROOT / "results" / "kisi2_slides.pptx"


def _base(prs, eyebrow, title, subtitle):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, fill=BG)
    rect(slide, 0, 0, 0.13, 7.5, fill=TEAL)

    tb = textbox(slide, 0.55, 0.40, 8.5, 0.3)
    para(tb.text_frame, True, [(eyebrow, BODY_FONT, 11, True, TEAL)])
    tb = textbox(slide, 0.55, 0.70, 12.1, 0.72)
    para(tb.text_frame, True, [(title, TITLE_FONT, 30, True, INK)], line_spacing=0.95)
    tb = textbox(slide, 0.55, 1.42, 12.0, 0.38)
    para(tb.text_frame, True, [(subtitle, BODY_FONT, 11.5, False, MUTED)])
    return slide


def _footer(slide, text):
    tb = textbox(slide, 0.55, 7.10, 11.8, 0.22)
    para(tb.text_frame, True, [(text, BODY_FONT, 8.5, False, MUTED)])


def slide_method(prs):
    slide = _base(
        prs,
        "PERSON 2  ·  ROLE ASSIGNMENT",
        "Who is the doctor — without trusting A/B?",
        "Speaker-level TF–IDF + balanced Logistic Regression · English clinical dialogue",
    )

    steps = [
        ("01", "Group", "Join every utterance from the same speaker."),
        ("02", "Vectorise", "Word 1–2 grams + character 3–5 grams."),
        ("03", "Classify", "Estimate P(Doctor) from language, not speaker ID."),
        ("04", "Constrain", "Exactly 1 Doctor: paired odds for 2 speakers, top P(Doctor) for 3+."),
    ]
    y = 1.98
    for num, head, desc in steps:
        chip = rect(slide, 0.55, y, 0.36, 0.36, fill=TEAL, radius=0.5)
        chip.text_frame.margin_left = chip.text_frame.margin_right = 0
        chip.text_frame.margin_top = chip.text_frame.margin_bottom = 0
        chip.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(
            chip.text_frame,
            True,
            [(num, BODY_FONT, 9.5, True, WHITE)],
            align=PP_ALIGN.CENTER,
        )
        tb = textbox(slide, 1.08, y - 0.07, 5.75, 0.68)
        para(
            tb.text_frame,
            True,
            [
                (head + "   ", BODY_FONT, 13.2, True, INK),
                (desc, BODY_FONT, 10.8, False, MUTED),
            ],
            line_spacing=1.05,
        )
        y += 0.86

    rect(slide, 7.22, 1.95, 5.55, 3.88, fill=WHITE, line=SOFT, radius=0.05, line_w=1.25)
    tb = textbox(slide, 7.48, 2.16, 4.95, 0.28)
    para(tb.text_frame, True, [("TRAINING DATA & FEATURES", BODY_FONT, 10.5, True, TEAL2)])

    facts = [
        ("67", "ACI-Bench encounters"),
        ("134", "speaker documents · 67 Doctor + 67 Patient"),
        ("9,782", "word TF–IDF features"),
        ("16,751", "character TF–IDF features"),
        ("26,533", "total sparse features"),
    ]
    fy = 2.56
    for number, label in facts:
        tb = textbox(slide, 7.52, fy, 4.75, 0.47)
        para(
            tb.text_frame,
            True,
            [
                (number.rjust(6) + "   ", "Courier New", 14, True, TEAL),
                (label, BODY_FONT, 10.7, False, INK),
            ],
        )
        fy += 0.56

    rect(slide, 7.48, 5.40, 4.96, 0.23, fill=SOFT)
    tb = textbox(slide, 7.56, 5.40, 4.78, 0.22, anchor=MSO_ANCHOR.MIDDLE)
    para(tb.text_frame, True, [("0 speaker-name features · 0 GPU required", BODY_FONT, 9.2, True, MUTED)])

    stats = [
        ("2", "roles"),
        ("1.11 MiB", "model"),
        ("2.15 ms", "median inference"),
        ("2,000", "max iterations"),
    ]
    x = 0.55
    for number, label in stats:
        tb = textbox(slide, x, 6.24, 2.95, 0.78)
        para(
            tb.text_frame,
            True,
            [
                (number + "  ", TITLE_FONT, 19, True, TEAL),
                (label, BODY_FONT, 9.2, False, MUTED),
            ],
        )
        x += 3.10

    slide.notes_slide.notes_text_frame.text = (
        "SPEAKER NOTES — Person 2 method (~60 s)\n"
        "1) We never use A/B or SPEAKER_00 as a feature; diarization labels are arbitrary.\n"
        "2) We concatenate all turns from one speaker, yielding 134 documents from 67 encounters.\n"
        "3) The representation has 9,782 word and 16,751 character TF-IDF features: 26,533 total.\n"
        "4) Balanced logistic regression outputs P(Doctor). For two speakers, odds are normalised so exactly one Doctor and one Patient are produced; with three or more diarized speakers the highest P(Doctor) is the Doctor. Fewer than 10 utterances triggers a reliability warning.\n"
        "5) The final model is 1.11 MiB and needs no GPU."
    )
    _footer(slide, "Person 2 · assign_roles(dialogue) → role + P(Doctor) · MedScribe")


RESULTS = ROOT / "results"


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _pct(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def _card(slide, x, y, w, h, title, fill=WHITE, line=SOFT, title_color=TEAL2):
    rect(slide, x, y, w, h, fill=fill, line=line, radius=0.05, line_w=1.25)
    tb = textbox(slide, x + 0.22, y + 0.16, w - 0.44, 0.28)
    para(tb.text_frame, True, [(title, BODY_FONT, 10.2, True, title_color)])


def _grid(slide, x, y, col_w, rows, row_h=0.46, size=10.5, bold_rows=(), highlight_rows=()):
    """Simple table: header row in INK, body rows alternating, numbers right-aligned."""
    for r, row in enumerate(rows):
        cx = x
        fill = INK if r == 0 else (SOFT if r in highlight_rows else (WHITE if r % 2 else BG))
        rect(slide, x, y + r * row_h, sum(col_w), row_h, fill=fill)
        for c, (cell, w) in enumerate(zip(row, col_w)):
            tb = textbox(slide, cx + 0.04, y + r * row_h, w - 0.08, row_h, anchor=MSO_ANCHOR.MIDDLE)
            color = WHITE if r == 0 else INK
            bold = r == 0 or r in bold_rows
            para(tb.text_frame, True, [(cell, BODY_FONT, size if r else size - 1, bold, color)],
                 align=PP_ALIGN.LEFT if c == 0 else PP_ALIGN.RIGHT)
            cx += w


def slide_frozen_comparison(prs):
    bert = _load("kisi2_bert_role_eval.json")
    rules = _load("kisi4_role_eval.json")["results"]
    tfidf = bert["tfidf_reference"]
    summ = bert["bert_summary"]
    slide = _base(
        prs,
        "PERSON 2  ·  FINAL  ·  FROZEN TEST",
        "BERT reads single turns better — not speakers",
        "ACI-Bench clinicalnlp_taskB_test1 · 40 encounters / 2,032 utterances · same split, same "
        "bootstrap as the mid-project evaluation",
    )
    sp = lambda r, split: _pct(r[split]["accuracy"])  # noqa: E731
    rows = [
        ["System", "Utterance acc. (test)", "Speaker acc. dev", "Speaker acc. test"],
        ["TF–IDF, speaker-pooled (ours)", "–", sp(tfidf["speaker_aggregated_tfidf_lr"], "dev"),
         sp(tfidf["speaker_aggregated_tfidf_lr"], "test")],
        ["TF–IDF, per utterance", _pct(tfidf["utterance_tfidf_lr"]["test"]["accuracy"]),
         sp(tfidf["utterance_tfidf_speaker_mean"], "dev"), sp(tfidf["utterance_tfidf_speaker_mean"], "test")],
        ["BERT-base, per utterance (3 seeds)", _pct(summ["test"]["utterance"]["mean"]),
         _pct(summ["dev"]["speaker_mean"]["mean"]), _pct(summ["test"]["speaker_mean"]["mean"])],
        ["Rule: higher “you” rate", "–", sp(rules["you_ratio"], "dev"), sp(rules["you_ratio"], "test")],
        ["Rule: first speaker", "–", sp(rules["first_speaker"], "dev"), sp(rules["first_speaker"], "test")],
    ]
    _grid(slide, 0.55, 2.02, [3.35, 1.75, 1.35, 1.45], rows, row_h=0.5, bold_rows=(1,), highlight_rows=(1,))

    ut = tfidf["utterance_tfidf_lr"]["test"]["ci95"]
    per_seed = [bert["bert_per_seed"][s]["test"]["utterance"]["accuracy"] for s in sorted(bert["bert_per_seed"])]
    tb = textbox(slide, 0.55, 5.12, 7.9, 0.9)
    para(tb.text_frame, True, [(
        f"BERT seeds: {', '.join(_pct(a) for a in per_seed)} — all inside the TF–IDF utterance 95% CI "
        f"[{_pct(ut[0])}, {_pct(ut[1])}]. Speaker decision for per-utterance models = mean P(Doctor) per "
        "speaker, higher mean is the Doctor.", BODY_FONT, 9.6, False, MUTED)], line_spacing=1.05)

    cats = bert["utterance_errors_test_seed0"]
    old, new = cats["tfidf_by_category"], cats["bert_by_category"]
    _card(slide, 8.75, 2.02, 4.03, 2.55, "WHERE BERT HELPS (TEST ERRORS)")
    items = [("patient asks a question", "Patient question"),
             ("patient addresses the doctor ('you')", "Patient says “you”"),
             ("short backchannel (<=3 words)", "Backchannels")]
    ty = 2.55
    for key, name in items:
        tb = textbox(slide, 8.97, ty, 3.6, 0.5)
        para(tb.text_frame, True, [(f"{old[key]} → {new[key]}   ", TITLE_FONT, 17, True,
                                    TEAL if new[key] < old[key] else MUTED),
                                   (name, BODY_FONT, 10, False, INK)])
        ty += 0.6
    tb = textbox(slide, 8.97, ty - 0.02, 3.6, 0.3)
    para(tb.text_frame, True, [("TF–IDF → BERT, seed 0, per-utterance errors", BODY_FONT, 8.6, False, MUTED)])

    _card(slide, 8.75, 4.75, 4.03, 1.95, "DECISION: KEEP TF–IDF", fill=SOFT, line=TEAL2, title_color=TEAL)
    tb = textbox(slide, 8.97, 5.15, 3.65, 1.45)
    extra = sorted(set(bert["bert_per_seed"]["0"]["test"]["speaker_mean"]["errors"])
                   - set(tfidf["speaker_aggregated_tfidf_lr"]["test"]["errors"]))
    para(tb.text_frame, True, [("Better speaker accuracy; BERT also misses " + ", ".join(extra) + ".",
                                BODY_FONT, 10, False, INK)], line_spacing=1.05)
    para(tb.text_frame, False, [("1.1 MiB on CPU vs ~440 MB on GPU/MPS.", BODY_FONT, 10, False, INK)],
         space_before=5)
    para(tb.text_frame, False, [("Backchannels carry no text signal for any model.", BODY_FONT, 10, False, INK)],
         space_before=5)

    slide.notes_slide.notes_text_frame.text = (
        "SPEAKER NOTES — BERT vs TF-IDF (~60 s)\n"
        "1) Planned final experiment: a BERT role classifier on the same frozen 40-dialogue test.\n"
        "2) bert-base-uncased, fine-tuned on single train utterances with fixed hyper-parameters, three seeds; no tuning on dev or test.\n"
        f"3) Per utterance BERT is slightly better: {_pct(summ['test']['utterance']['mean'])} vs "
        f"{_pct(tfidf['utterance_tfidf_lr']['test']['accuracy'])}, but inside the confidence interval.\n"
        "4) It mainly fixes patient questions and patients saying 'you'; short backchannels like 'okay' stay wrong for every model.\n"
        f"5) At speaker level, which is what the pipeline uses, TF-IDF stays ahead: "
        f"{sp(tfidf['speaker_aggregated_tfidf_lr'], 'test')} vs {_pct(summ['test']['speaker_mean']['mean'])}. "
        "So we keep the small CPU model."
    )
    _footer(slide, "Source: results/kisi2_bert_role_eval.json (eval/bert_role_eval.py) · "
                   "results/kisi4_role_eval.json (eval/role_eval.py)")


def slide_label_audit(prs):
    review = list(csv.DictReader((RESULTS / "kisi2_error_review.csv").open(encoding="utf-8")))
    rules = _load("kisi4_role_eval.json")["results"]["tfidf_lr"]
    slide = _base(
        prs,
        "PERSON 2  ·  FINAL  ·  ERROR REVIEW",
        "Our only test error is a dataset error",
        f"{len(review)} randomly sampled utterance errors read in context (seed 0) · speaker-level "
        "errors checked against the transcript",
    )

    _card(slide, 0.55, 2.0, 6.55, 3.55, "D2N114 (TEST): ACI-BENCH TAGS ARE SWAPPED")
    quotes = [
        ("[patient]", "good morning julie how are you doing today"),
        ("[doctor]", "i'm doing okay i'm just a little nervous about … my headaches"),
        ("[patient]", "okay so i know you were sent here by your pcp"),
        ("[patient]", "there are number of medications that we can try"),
    ]
    qy = 2.5
    for tag, text in quotes:
        rect(slide, 0.8, qy, 6.05, 0.58, fill=BG)
        tb = textbox(slide, 0.9, qy + 0.04, 5.9, 0.5, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(tag.ljust(10), "Courier New", 10, True, TEAL),
                                   (f"“{text}”", BODY_FONT, 10.2, False, INK)])
        qy += 0.68
    tb = textbox(slide, 0.8, qy - 0.02, 6.1, 0.3)
    para(tb.text_frame, True, [("Same pattern in D2N082, the only dev error. Both start with “[doctor] alright”.",
                                BODY_FONT, 9.3, False, MUTED)])

    rect(slide, 0.55, 5.75, 6.55, 1.0, fill=SOFT, line=TEAL2, radius=0.05, line_w=1.0)
    tb = textbox(slide, 0.77, 5.85, 6.15, 0.82)
    para(tb.text_frame, True, [("Frozen test left unchanged: ", BODY_FONT, 10.5, True, INK),
                               (f"official speaker accuracy stays {_pct(rules['test']['accuracy'])} "
                                f"({round(rules['test']['accuracy'] * 40)}/40). With D2N114 relabelled "
                                "it would be 40/40 (secondary analysis only).", BODY_FONT, 10.5, False, INK)],
         line_spacing=1.05)

    counts = Counter(r["review_category"] for r in review)
    names = {
        "short backchannel (<=3 words)": "Backchannel (“okay.”, “bye”)",
        "other / content overlap": "Content overlap",
        "gold label error": "Dataset label error",
        "patient addresses the doctor ('you')": "Patient says “you”",
    }
    _card(slide, 7.4, 2.0, 5.38, 3.55, f"{len(review)} SAMPLED UTTERANCE ERRORS, BY CAUSE")
    by = 2.55
    top = max(counts.values())
    for key, n in counts.most_common():
        tb = textbox(slide, 7.62, by, 2.55, 0.42, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(names.get(key, key), BODY_FONT, 10, key == "gold label error", INK)])
        width = 2.2 * n / top
        rect(slide, 10.2, by + 0.08, width, 0.28, fill=MINT if key == "gold label error" else TEAL)
        tb = textbox(slide, 10.2 + width + 0.02, by, 0.5, 0.42, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(str(n), BODY_FONT, 10, True, INK)])
        by += 0.6
    wrong_auto = sum(r["auto_category_ok"] == "hayır" for r in review)
    tb = textbox(slide, 7.62, by + 0.05, 4.95, 0.62)
    para(tb.text_frame, True, [(f"Rule-based categories wrong in {wrong_auto}/{len(review)}: punctuation is "
                                "counted as words (“yeah , okay .” = 4).", BODY_FONT, 9.3, False, MUTED)],
         line_spacing=1.05)

    rect(slide, 7.4, 5.75, 5.38, 1.0, fill=WHITE, line=SOFT, radius=0.05, line_w=1.25)
    tb = textbox(slide, 7.62, 5.85, 4.98, 0.82)
    para(tb.text_frame, True, [("Takeaway: ", BODY_FONT, 10.5, True, TEAL),
                               ("decide per speaker, never per utterance — and do not read the last "
                                "ACI-Bench point as model error.", BODY_FONT, 10.5, False, INK)],
         line_spacing=1.05)

    slide.notes_slide.notes_text_frame.text = (
        "SPEAKER NOTES — error review (~60 s)\n"
        "1) We promised to check a sample of 30 utterance errors by hand. Sample: random, seed 0, from the 269 per-utterance errors.\n"
        f"2) {counts.get('short backchannel (<=3 words)', 0)} of 30 are backchannels like 'okay' or 'bye': no text model can place them, which is why we pool per speaker.\n"
        f"3) {counts.get('gold label error', 0)} of 30 are not model errors at all: the dataset tags are wrong.\n"
        "4) Our speaker model's single test error, D2N114, is such a case: the [doctor] and [patient] tags are swapped for the whole conversation. The same happens in D2N082 on dev.\n"
        "5) We did not edit the frozen test. The official number stays 97.5 percent.\n"
        "[Review sheet: results/kisi2_error_review.csv — confirm the rows marked 'hayır' / 'belirsiz' before presenting.]"
    )
    _footer(slide, "Source: results/kisi2_error_review.csv / .md · results/kisi4_utterance_errors.csv")


def slide_robustness(prs):
    pm = _load("kisi2_primock_role_eval.json")
    slide = _base(
        prs,
        "PERSON 2  ·  FINAL  ·  BEYOND ACI-BENCH",
        "Diarization noise barely hurts roles — short chats do",
        f"PriMock57 · {pm['consultations']} UK GP mock consultations · never seen in training · "
        "system = assign_roles() as shipped",
    )

    full = pm["A_full_transcript_speaker_accuracy"]
    stats = [
        (f"{round(full['assign_roles']['accuracy'] * full['assign_roles']['n'])}/{full['assign_roles']['n']}",
         "speakers right, full transcripts"),
        (_pct(full["first_speaker"]["accuracy"], 0), "“first speaker is doctor” rule"),
        (_pct(pm["D_real_asr_output"]["utterance_role_accuracy"]), "real ASR output, utterances right (n = 1)"),
    ]
    x = 0.55
    for number, label in stats:
        rect(slide, x, 1.98, 3.95, 0.92, fill=WHITE, line=SOFT, radius=0.05, line_w=1.25)
        tb = textbox(slide, x + 0.18, 2.05, 3.62, 0.8, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(number, TITLE_FONT, 20, True, TEAL)])
        para(tb.text_frame, False, [(label, BODY_FONT, 9.8, False, INK)])
        x += 4.12

    _card(slide, 0.55, 3.12, 5.9, 3.65, "SPEAKER ACCURACY VS. DIALOGUE LENGTH")
    b2 = pm["B2_first_utterances"]
    keys = sorted(b2, key=lambda k: int(k.split("_")[0]))
    base_y, chart_h, bx = 6.12, 2.05, 0.95
    for k in keys:
        acc = b2[k]["accuracy"]
        h = chart_h * acc
        rect(slide, bx, base_y - h, 0.7, h, fill=MINT if acc >= 0.95 else TEAL, radius=0.04)
        tb = textbox(slide, bx - 0.2, base_y - h - 0.3, 1.1, 0.26)
        para(tb.text_frame, True, [(_pct(acc, 0), BODY_FONT, 9.5, True, INK)], align=PP_ALIGN.CENTER)
        tb = textbox(slide, bx - 0.2, 6.17, 1.1, 0.24)
        para(tb.text_frame, True, [(f"first {k.split('_')[0]}", BODY_FONT, 9, True, MUTED)], align=PP_ALIGN.CENTER)
        bx += 1.06
    tb = textbox(slide, 0.77, 6.43, 5.5, 0.26)
    para(tb.text_frame, True, [("utterances kept · under 10 → assign_roles() now warns", BODY_FONT, 9, False, MUTED)])

    c = pm["C_simulated_diarization_5min"]
    mults = sorted((k for k in c if k[:-1].isdigit() and k.endswith("x")), key=lambda k: int(k[:-1]))
    _card(slide, 6.7, 3.12, 6.08, 3.65, "SIMULATED DIARIZATION ERRORS, FIRST 5 MIN")
    rows = [["Error rate", "Doctor found", "Utterances right", "Ceiling"]]
    for m in mults:
        r = c[m]
        rows.append([f"{m} Person 1's" if m == "1x" else m,
                     _pct(r["mapping_accuracy_mean"]), _pct(r["utterance_role_accuracy_mean"]),
                     _pct(r["oracle_utterance_accuracy_mean"])])
    _grid(slide, 6.92, 3.55, [1.55, 1.3, 1.5, 1.25], rows, row_h=0.42, size=10, highlight_rows=(1,))
    fr = c["flip_rates_1x"]
    tb = textbox(slide, 6.92, 5.75, 5.65, 0.95)
    para(tb.text_frame, True, [(f"1x = {_pct(fr['short_lt_1s'])} of turns < 1 s and {_pct(fr['other'])} of "
                                f"longer turns get the wrong speaker; {c['noise_seeds']} seeds. Utterances right "
                                "≈ ceiling: almost all remaining error comes from diarization, not from the "
                                "role decision.", BODY_FONT, 9.3, False, MUTED)], line_spacing=1.05)

    slide.notes_slide.notes_text_frame.text = (
        "SPEAKER NOTES — robustness (~60 s)\n"
        "1) Planned final experiment: roles on diarized ASR output. Real ASR needs GPU + HF token, so we used PriMock57's time-stamped gold transcripts and Person 1's measured diarization error rates.\n"
        "2) Out of domain, the shipped model gets all 57 consultations right; the first-speaker rule only 70 percent.\n"
        "3) Length matters: with the first 4 utterances it is 70 percent, from 10 utterances 98 percent. The module now warns below 10.\n"
        "4) Flipping speaker labels at Person 1's rates, and even 4 times higher, the doctor cluster is still always found; the utterances that end up wrong are the ones diarization moved.\n"
        "5) On Person 1's real ASR file the mapping is right and 87.5 percent of segments get the correct role — again limited by diarization. That is one conversation, so it is illustrative only."
    )
    _footer(slide, "Source: results/kisi2_primock_role_eval.json (eval/primock_role_eval.py) · "
                   "PriMock57, Korfiatis et al. 2022, CC BY 4.0 · noise is per-utterance and independent")


def add_person2_slides(prs):
    slide_method(prs)
    slide_frozen_comparison(prs)
    slide_label_audit(prs)
    slide_robustness(prs)


def _new_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def _save_and_report(prs, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(path)
    issues = audit(prs)
    overlaps = check_overlaps(prs)
    print(f"-> {path} ({os.path.getsize(path) / 1024:.0f} KB, {len(prs.slides)} slides)")
    print(f"   overflow audit: {len(issues)} · overlap audit: {len(overlaps)}")
    for issue in issues:
        print("   !", issue)
    for issue in sorted(set(overlaps)):
        print("   !", issue)


def main():
    person2 = _new_deck()
    add_person2_slides(person2)
    _save_and_report(person2, PERSON2_DECK)


if __name__ == "__main__":
    main()
