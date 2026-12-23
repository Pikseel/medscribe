"""MedScribe final presentation (CSE 484, Dec 2026) — assembled by Kişi 4 (Akif).

Follows the final-presentation assignment (Dec 21): at most 15 talk slides in the required
order, then appendix slides A1–A6 (graded, not presented), in one PDF named Team17_Final.pdf.

    talk  1  title, research question, "no" result          Kişi 4
          2  motivation and related work                     Kişi 4
          3  data                                            Kişi 4
          4  method as implemented (pipeline)                Kişi 4
          5  ASR + diarization                               Kişi 1 · Alp     (asr/build_slides.py)
          6  role classifier: method                         Kişi 2 · Yusuf   (roles/build_final_slides.py)
          7  role classifier: results vs baselines           Kişi 2 · Yusuf
          8  baseline vs method: the one change              Kişi 3 · Ali     (notes/build_final_slides.py)
          9  evaluation setup                                Kişi 4
         10  main results table                              Kişi 4 (numbers from results/kisi3_final_notes.*)
         11  ablation / second model (research lead)         Kişi 3 · Ali
         12  error analysis                                  Kişi 4 (counts from results/, review by Kişi 2)
         13  live demo                                       Kişi 4
         14  conclusion and limitations                      Kişi 4
    appendix A1–A6 (+ A7 demo screenshot)                    Kişi 4, from results/ and report/sections/

Every number is read from the results files at build time.

    python -m app.build_final_deck   ->  results/Team17_FinalPresentation.pptx
    (PDF: soffice --headless --convert-to pdf results/Team17_FinalPresentation.pptx, rename to Team17_Final.pdf)
"""
import csv
import glob
import json
import os
import random
import re
import statistics as st

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from app.build_deck import R, base, card, label, lines, notes, pct, table
from asr.build_slides import s_asr, wer
from notes.build_final_slides import s_notes_design, s_notes_results
from notes.compare_notes import sentences
from notes.build_slides import (BODY_FONT, INK, MINT, MUTED, SOFT, TEAL, TEAL2, TITLE_FONT,
                                WHITE, para, rect, textbox)
from roles.build_final_slides import s_roles_method, s_roles_results

TEAM = [("Alp Enes Şeker", "ASR"), ("Yusuf Eren Nalbant", "roles"),
        ("Ali Iskif", "notes · research lead (CSE 654)"), ("Mehmet Akif Çavuş", "demo + integration")]
REPO = "github.com/Pikseel/medscribe"
QWEN = {"Qwen/Qwen2.5-7B-Instruct": "Qwen2.5-7B", "Qwen/Qwen3.5-9B": "Qwen3.5-9B"}
COND = {"rolsuz": "no labels (baseline)", "rollu": "gold labels", "predicted": "predicted labels (ours)"}
FEEDBACK = "oral only: positive, no changes requested. We kept the structure and built on it."
# Every blood pressure spoken as "X over Y" in the 40 test transcripts, compared with the Qwen2.5-7B notes.
# Wrong values only (omissions not counted): dialogue, spoken, note with predicted labels, note without labels.
WRONG_BP = [("D2N110", "110/65", "140/65", "110/65"), ("D2N116", "116/84", "160/84", "160/84"),
            ("D2N121", "120/77", "125/77", "120/77")]
# First complete Qwen2.5-7B run (another transformers version), reported in notes/final_findings.md.
RUN1 = "0.437 with gold labels vs 0.469 without: Δ -0.031 [-0.050, -0.014]"


# ------------------------------------------------------------------ data
def boot_ci(values, n=2000, seed=0):
    rnd = random.Random(seed)
    k = len(values)
    means = sorted(sum(values[rnd.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def load():
    d = {"roles": json.load(open(R("results", "kisi4_role_eval.json"))),
         "bert": json.load(open(R("results", "kisi2_bert_role_eval.json"))),
         "primock": json.load(open(R("results", "kisi2_primock_role_eval.json")))}
    rows = list(csv.DictReader(open(R("results", "kisi3_final_notes.csv"), encoding="utf-8")))
    notes_ = {}
    for r in rows:
        notes_.setdefault((QWEN[r["model"]], r["condition"]), []).append(r)
    d["notes"] = notes_
    d["n_dialogues"] = len({r["dialogue_id"] for r in rows})
    md = open(R("results", "kisi3_final_notes.md"), encoding="utf-8").read()
    diff = {}
    for model, contrast, metric, m, lo, hi in re.findall(
            r"\| (Qwen/[^|]+?) \| (\w+ - \w+) \| (\w+) \| ([+-]\d\.\d+) \| \[([+-]\d\.\d+), ([+-]\d\.\d+)\] \|", md):
        diff[(QWEN[model], contrast, metric)] = (float(m), float(lo), float(hi))
    assert ("Qwen2.5-7B", "predicted - rolsuz", "rouge1") in diff, "paired differences not found"
    d["diff"] = diff
    d["asr"] = {m: list(csv.DictReader(open(R("results", f"kisi1_eval_{m}.csv"), encoding="utf-8")))
                for m in ("small", "medium")}
    return d


def mean_ci(rows, key):
    v = [float(r[key]) for r in rows]
    lo, hi = boot_ci(v)
    return st.mean(v), st.stdev(v), lo, hi


def real(lo, hi):
    return "yes" if lo > 0 or hi < 0 else "no"


def md_table(path):
    """Rows of the first markdown table in a report section (header skipped)."""
    out = []
    for line in open(R(*path), encoding="utf-8"):
        if line.startswith("|") and not line.startswith("|---"):
            out.append([c.strip().replace("`", "") for c in line.strip().strip("|").split("|")])
    return out[1:]


def small(s, x, y, w, h, items, size=10.5, gap=3):
    return lines(s, x, y, w, h, items, size=size, gap=gap)


# ------------------------------------------------------------------ talk
def s_title(prs, d):
    q = d["diff"][("Qwen2.5-7B", "predicted - rolsuz", "rouge1")]
    q35 = d["diff"][("Qwen3.5-9B", "predicted - rolsuz", "rouge1")]
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, fill=INK)
    tb = textbox(s, 0.7, 0.45, 12, 0.35)
    para(tb.text_frame, True, [("CSE 484 FINAL PROJECT  ·  TEAM 17  ·  MEDSCRIBE", BODY_FONT, 12, True, MINT)])
    tb = textbox(s, 0.7, 0.95, 12, 0.9)
    para(tb.text_frame, True, [("MedScribe: speaker roles and SOAP notes from doctor–patient conversations",
                                TITLE_FONT, 23, True, WHITE)], line_spacing=1.05)
    label(s, 0.7, 2.05, 6, "RESEARCH QUESTION", color=SOFT)
    tb = textbox(s, 0.7, 2.4, 11.9, 1.0)
    para(tb.text_frame, True, [("Do Doctor / Patient speaker labels improve the SOAP note an LLM writes "
                                "from a transcript?", TITLE_FONT, 24, True, WHITE)], line_spacing=1.05)
    rect(s, 0.7, 3.65, 11.9, 1.75, fill=TEAL, radius=0.04)
    tb = textbox(s, 1.0, 3.78, 11.4, 1.55)
    para(tb.text_frame, True, [("ANSWER:  NO", BODY_FONT, 16, True, WHITE)])
    para(tb.text_frame, False, [(f"On {d['n_dialogues']} frozen ACI-Bench test dialogues, labels from our classifier "
                                 f"change ROUGE-1 by {q[0]:+.3f} [95% CI {q[1]:+.3f}, {q[2]:+.3f}] with Qwen2.5-7B "
                                 f"(lower) and by {q35[0]:+.3f} [{q35[1]:+.3f}, {q35[2]:+.3f}] with Qwen3.5-9B "
                                 "(no measurable difference).", BODY_FONT, 14, False, WHITE)], space_before=6, line_spacing=1.1)
    x = 0.7
    for name, role in TEAM:
        lead = "research lead" in role
        rect(s, x, 5.95, 2.85, 0.95, fill=MINT if lead else TEAL2, radius=0.12)
        tb = textbox(s, x, 6.0, 2.85, 0.85, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(name + (" ★" if lead else ""), BODY_FONT, 13, True, INK if lead else WHITE)],
             align=PP_ALIGN.CENTER)
        para(tb.text_frame, False, [(role, BODY_FONT, 10, False, INK if lead else SOFT)], align=PP_ALIGN.CENTER)
        x += 3.0
    notes(s, "Slide 1 (~40 s, Akif): Team 17, MedScribe. Our question: do Doctor/Patient labels help an LLM "
             "write a SOAP note? The answer is no: with Qwen2.5 the labels lower ROUGE, with Qwen3.5 "
             "there is no measurable difference. Ali is our research lead.")


def s_motivation(prs):
    s = base(prs, "MOTIVATION AND RELATED WORK", "Diarization says who spoke, not who is the doctor")
    card(s, 0.55, 1.65, 5.2, 5.25, accent=TEAL)
    label(s, 0.8, 1.8, 4.8, "WHY THE QUESTION MATTERS")
    lines(s, 0.8, 2.2, 4.8, 4.6, [
        "Writing the visit note (SOAP: Subjective, Objective, Assessment, Plan) takes a large share of a "
        "clinician's time.",
        "ASR + diarization give SPEAKER_00 / SPEAKER_01, not doctor and patient.",
        "“Any fever?” “No.” is a negative finding, not a complaint: who said what should decide S vs A/P.",
        "If labels help, an end-to-end system needs a role step; if not, it can skip it.",
    ], size=13, gap=9)
    work = [("Krishna et al. 2021", "SOAP notes from conversations by extracting and then summarising "
             "the utterances for each section; trained models.",
             "we train nothing for the note: a frozen prompt, and only the speaker labels vary."),
            ("Brake & Schaaf 2024", "Whole-note vs per-section models: < 1% ROUGE apart, yet humans see "
             "a consistency difference.",
             "we vary the input instead of the model design; we also see ROUGE miss what reading shows."),
            ("Wang, H. et al. 2025", "A 13B open model adapted through several training stages: physicians "
             "rated 92.8% of individual evaluations acceptable or better.",
             "our prompt-only setup is the no-adaptation end of that scale.")]
    y = 1.65
    for name, what, ours in work:
        card(s, 5.95, y, 6.85, 1.65)
        tb = textbox(s, 6.15, y + 0.1, 6.5, 1.5)
        para(tb.text_frame, True, [(name, BODY_FONT, 12.5, True, TEAL2)])
        para(tb.text_frame, False, [(what, BODY_FONT, 11.5, False, INK)], space_before=3, line_spacing=1.05)
        para(tb.text_frame, False, [("Ours: ", BODY_FONT, 11.5, True, INK), (ours, BODY_FONT, 11.5, False, INK)],
             space_before=3, line_spacing=1.05)
        y += 1.8
    notes(s, "Slide 2 (~1 min, Akif): Diarization gives anonymous speakers, but who said what decides the SOAP "
             "section. Closest work: Krishna 2021 builds section-wise trained models; Brake & Schaaf 2024 show "
             "ROUGE hides consistency differences; Wang 2025 adapts a 13B model through several training stages. We keep model and "
             "prompt frozen and change only whether speaker labels are shown.")


def s_data(prs, d):
    c = d["roles"]["counts"]
    s = base(prs, "DATA", "Two public datasets; the test set is frozen")
    rows = [["Split (ACI-Bench, by encounter)", "Encounters", "Utterances", "Used for"],
            ["train", c["train"]["encounters"], f"{c['train']['utterances']:,}", "role classifier"],
            ["dev", c["dev"]["encounters"], f"{c['dev']['utterances']:,}", "checking models"],
            ["test (frozen)", c["test"]["encounters"], f"{c['test']['utterances']:,}",
             "roles + note experiment"]]
    table(s, 0.55, 1.65, [3.6, 1.45, 1.5, 2.55], rows, row_h=0.44, size=11.5, bold_rows=(3,))
    small(s, 0.55, 3.55, 9.1, 3.4, [
        [("Licences: ", True), ("ACI-Bench (Yim et al., 2023) and PriMock57 (Papadopoulos Korfiatis et al., 2022), "
                                "both CC BY 4.0. No real patient data.", False)],
        [("Preprocessing: ", True), ("[doctor] / [patient] tags become gold roles; one JSON file per dialogue; "
                                     "guest lines dropped (38 dev, 50 test), which leaves two encounters doctor-only (D2N076 dev, D2N099 test). Reference notes: machine-drafted, then corrected by experts.", False)],
        [("Frozen: ", True), ("the 40 test encounters were fixed at mid-project and never used for training, "
                              "model tuning or prompt changes; the prompt was frozen before the test run.", False)],
        [("PriMock57: ", True), ("57 mock consultations, doctor and patient on separate channels: ASR/diarization "
                                 "test (20 consultations, first 5 min) and out-of-domain role test.", False)],
    ], size=11.5, gap=6)
    card(s, 9.85, 1.65, 2.95, 5.25, fill=WHITE, accent=MINT)
    label(s, 10.05, 1.78, 2.7, "ONE REAL TEST EXAMPLE · D2N092")
    lines(s, 10.05, 2.15, 2.7, 3.0, [
        [("Doctor: ", True), ("why are we seeing you today?", False)],
        [("Patient: ", True), ("um, my arm hurts right here. kind of toward my wrist.", False)],
        [("Doctor: ", True), ("how did that happen?", False)],
        [("Patient: ", True), ("i was playing tennis, and when i went to hit … a backhand …", False)],
    ], size=10.5, gap=4)
    label(s, 10.05, 4.3, 2.7, "REFERENCE NOTE (EXCERPT)")
    lines(s, 10.05, 4.65, 2.7, 1.6, ["CC: Right arm pain.", "HPI: Ms. Martinez is a 43-year-old female who "
                                    "presents … She denies any numbness or tingling in her hand."], size=10, gap=3)
    notes(s, "Slide 3 (~1 min, Akif): ACI-Bench: 67 / 20 / 40 encounters, split by encounter, CC BY 4.0. The 40 "
             "test encounters are frozen: the role classifier and the note experiment are both scored on them. "
             "PriMock57 is used for audio and out-of-domain roles. Right: one real test conversation and the "
             "start of its expert-corrected reference note.")


def s_method(prs):
    s = base(prs, "METHOD AS IMPLEMENTED", "Four modules, one shared JSON format")
    s.shapes.add_picture(R("report", "figures", "pipeline.png"), Inches(0.55), Inches(1.65), width=Inches(12.2))
    owners = [("1 · ASR + diarization", "Alp", "pretrained (WhisperX, pyannote)"),
              ("2 · Speaker roles", "Yusuf", "trained by us (TF-IDF + LR)"),
              ("3 · SOAP note", "Ali", "Qwen2.5-7B, frozen prompt"),
              ("4 · Demo + integration", "Akif", "Gradio, text or audio, Colab T4")]
    x = 0.55
    for mod, who, how in owners:
        card(s, x, 4.75, 2.95, 1.45, accent=MINT)
        tb = textbox(s, x + 0.2, 4.85, 2.65, 1.3)
        para(tb.text_frame, True, [(mod, BODY_FONT, 13, True, INK)])
        para(tb.text_frame, False, [(who, BODY_FONT, 12, True, TEAL)], space_before=4)
        para(tb.text_frame, False, [(how, BODY_FONT, 11, False, MUTED)], space_before=2)
        x += 3.08
    tb = textbox(s, 0.55, 6.35, 12.2, 0.7)
    para(tb.text_frame, True, [("Baseline = the note module given the transcript without speaker labels. Method = "
                                "the same module given the Doctor / Patient labels from step 2. Slides 5–7 show how "
                                "the labels are produced, slide 8 the one change.", BODY_FONT, 12.5, False, INK)],
         line_spacing=1.1)
    notes(s, "Slide 4 (~45 s, Akif): Audio goes through WhisperX and pyannote, our classifier labels the "
             "speakers, the LLM writes the note, and the demo shows it. The baseline is the same note module "
             "without labels; our method adds the labels from step 2.")


def s_eval(prs, d):
    q = d["diff"][("Qwen2.5-7B", "predicted - rolsuz", "rouge1")]
    half = (q[2] - q[1]) / 2
    q35 = d["diff"][("Qwen3.5-9B", "predicted - rolsuz", "rouge1")]
    half35 = (q35[2] - q35[1]) / 2
    s = base(prs, "EVALUATION SETUP", "Real means: the paired 95% CI excludes 0")
    blocks = [("NOTES · METRIC", ["ROUGE-1 F1 against the ACI-Bench reference note (primary); ROUGE-2 and "
                                  "ROUGE-L; rouge-score 0.1.2 with stemming.",
                                  "Structural checks: note length / transcript, first-person sentences in S, "
                                  "spoken-language residue."]),
              ("NOTES · SPREAD", [f"{d['n_dialogues']} test dialogues × 3 conditions × 2 models = 240 notes.",
                                  "Greedy decoding (temperature 0), so no sampling seeds; a second Qwen2.5 run gave a similar result (A2).",
                                  "Paired bootstrap over dialogues: 2,000 resamples, seed 0, 95% percentile CI."]),
              ("DECISION RULE", ["A difference is real only if its paired 95% CI excludes 0.",
                                 "Fixed in our mid-project Project Card (field 7, Nov 11), before the 40-dialogue run.",
                                 "No fixed ROUGE threshold: the smallest real difference depends on the paired spread. Observed CI "
                                 f"half-width: {half:.3f} (Qwen2.5), {half35:.3f} (Qwen3.5)."]),
              ("ROLES · METRIC", ["Speaker accuracy: is the doctor found in each test encounter?",
                                  "95% CI from an encounter bootstrap (2,000 resamples, seed 0); BERT over 3 seeds.",
                                  "Role model fixed at mid-project; the frozen test was not used for tuning."])]
    pos = [(0.55, 1.65), (6.75, 1.65), (0.55, 4.3), (6.75, 4.3)]
    for (x, y), (head, items) in zip(pos, blocks):
        card(s, x, y, 6.05, 2.45, accent=TEAL if head != "DECISION RULE" else MINT)
        label(s, x + 0.25, y + 0.12, 5.6, head)
        lines(s, x + 0.25, y + 0.5, 5.6, 1.9, items, size=12, gap=6)
    notes(s, f"Slide 9 (~45 s, Akif): The primary metric is ROUGE-1 against the reference note on the 40 "
             f"frozen dialogues. Decoding is greedy, so there are no sampling seeds; spread comes from a paired "
             f"bootstrap over dialogues. Our rule: a difference is real only if the 95% CI excludes zero, which "
             f"at n = 40 means about ±{half:.2f}. The rule was fixed in our "
             f"mid-project Project Card.")


def s_main_results(prs, d):
    s = base(prs, "MAIN RESULTS · FROZEN TEST SET", "Labels do not beat the no-label baseline")
    head = ["Model · input", "ROUGE-1  mean [95% CI]", "ROUGE-2", "ROUGE-L", "Δ ROUGE-1 vs baseline [95% CI]", "Real?"]
    rows, bold = [head], []
    for model in ("Qwen2.5-7B", "Qwen3.5-9B"):
        for cond in ("rolsuz", "rollu", "predicted"):
            r = d["notes"][(model, cond)]
            m1, _, lo1, hi1 = mean_ci(r, "rouge1")
            m2 = st.mean(float(x["rouge2"]) for x in r)
            ml = st.mean(float(x["rougeL"]) for x in r)
            if cond == "rolsuz":
                delta, verdict = "baseline", "–"
            else:
                m, lo, hi = d["diff"][(model, f"{cond} - rolsuz", "rouge1")]
                delta = f"{m:+.3f} [{lo:+.3f}, {hi:+.3f}]"
                verdict = real(lo, hi) + (", lower" if hi < 0 else "")
            rows.append([f"{model} · {COND[cond]}", f"{m1:.3f} [{lo1:.3f}, {hi1:.3f}]", f"{m2:.3f}", f"{ml:.3f}",
                         delta, verdict])
            if cond == "predicted":
                bold.append(len(rows) - 1)
    table(s, 0.55, 1.7, [3.75, 2.35, 1.05, 1.05, 2.9, 1.15], rows, row_h=0.5, size=11.5, bold_rows=bold)
    small(s, 0.55, 5.4, 12.2, 1.5, [
        f"n = {d['n_dialogues']} dialogues per row; CIs from bootstrap over dialogues (rows) and paired bootstrap "
        "(Δ), 2,000 resamples, seed 0. Bold: labels predicted by our classifier on ACI-Bench transcripts.",
        [("Qwen2.5-7B: ", True), ("the labels lower ROUGE-1, and the difference is real (CI below 0). ", False),
         ("Qwen3.5-9B: ", True), ("no real difference. Gold and predicted labels give identical notes on "
                                  "39 of 40 dialogues.", False)],
    ], size=12, gap=6)
    notes(s, "Slide 10 (~1 min 15 s, Akif): One row per system. The baseline is no labels. With Qwen2.5 both "
             "label conditions are about 0.033 ROUGE-1 worse and the CI excludes zero, so that difference is "
             "real. With Qwen3.5 the difference is inside the noise. Predicted labels behave like gold labels, "
             "so the classifier's errors are not what drives the result.")


def s_sentence_errors(cond, folder="final_outputs"):
    """Surface errors in the S section, one category per sentence (first match wins), per dialogue.

    repeat: a sentence of >= 4 words already written in the same note; broken: a split contraction
    ("did n't"); filler: "uh" / "um". Sentence splitting as in notes/compare_notes.py."""
    out = {}
    for path in sorted(glob.glob(R("notes", folder, f"*_{cond}.json"))):
        seen, found = set(), []
        for sent in sentences(json.load(open(path, encoding="utf-8"))["S"]):
            low = sent.lower()
            key = tuple(re.findall(r"[a-z0-9]+", low))
            if len(key) >= 4 and key in seen:
                found.append("repeat")
                continue
            seen.add(key)
            if re.search(r"\s+n't\b", low):
                found.append("broken")
            elif re.search(r"\b(uh|um)\b", low):
                found.append("filler")
        out[os.path.basename(path).split("_")[0]] = found
    return out


def s_errors(prs, d):
    fin, base_ = s_sentence_errors("predicted"), s_sentence_errors("rolsuz")
    bp_f = {x[0] for x in WRONG_BP if x[2] != x[1]}
    bp_b = {x[0] for x in WRONG_BP if x[3] != x[1]}

    def n(x, cat):
        return sum(v.count(cat) for v in x.values())

    def total(x, bp):
        return sum(map(len, x.values())) + len(bp)

    def in_notes(x, bp):
        return len({k for k, v in x.items() if v} | bp)

    tf, tb_ = total(fin, bp_f), total(base_, bp_b)
    top = fin["D2N120"].count("repeat")
    s = base(prs, "ERROR ANALYSIS", "More errors with labels, in only a few notes")
    rows = [["Error in the note (Qwen2.5-7B)", "Predicted labels", "No labels (baseline)", "Example, final system"],
            ["Repeated sentence in S", n(fin, "repeat"), n(base_, "repeat"), "D2N120: “i used to like playing golf.” written again"],
            ["Broken contraction in S", n(fin, "broken"), n(base_, "broken"), "D2N104: “i did n't know that.”"],
            ["Filler kept in S", n(fin, "filler"), n(base_, "filler"), "D2N097: “um , mostly virtually , um , but …”"],
            ["Wrong blood pressure", len(bp_f), len(bp_b), "D2N110: “one ten over sixty five” → 140/65"],
            ["Total", tf, tb_, f"in {in_notes(fin, bp_f)} of 40 notes vs {in_notes(base_, bp_b)} of 40"]]
    table(s, 0.55, 1.65, [3.6, 1.75, 2.05, 4.85], [list(map(str, x)) for x in rows], row_h=0.46, size=12, bold_rows=(5,))
    label(s, 0.55, 4.62, 7.0, "WHAT CHANGED COMPARED WITH THE BASELINE")
    small(s, 0.55, 4.96, 7.2, 2.0, [
        f"Repetition causes most of the increase, and one note (D2N120) has {top} of the {n(fin, 'repeat')} repeats. "
        "This is a few bad notes, not a general shift.",
        "Fillers do not increase. One wrong blood pressure (D2N116) occurs with and without labels.",
        "How counted: fixed rules, one category per sentence; every blood pressure spoken in the 40 transcripts was "
        "compared with the note. Clinical errors were not annotated.",
    ], size=11.5, gap=6)
    card(s, 7.95, 4.62, 4.85, 2.35, accent=MINT)
    label(s, 8.15, 4.7, 4.5, "ROLE MODULE · 30 ERRORS, LLM-CATEGORISED")
    small(s, 8.15, 5.04, 4.5, 1.9, [
        [("17  short back-channel ", True), ("“okay .”, “bye .”", False)],
        [("5  other ", True), ("4 are clear doctor lines the model missed", False)],
        [("5  dataset tag error ", True), ("D2N114: “i know you were sent here by …” = Patient", False)],
        [("3  patient says “you” ", True), ("addresses the doctor directly", False)],
        "Sampled from the per-utterance model, not the final one.",
    ], size=10.5, gap=3)
    notes(s, f"Slide 12 (~1 min 15 s, Akif): We count {tf} errors in the final system's notes and {tb_} without labels. "
             f"Most of the increase is repeated sentences, and {top} of them are in one note, D2N120. So labels do not shift "
             "every note; they sometimes break one badly. We also compared every blood pressure said in the transcripts "
             "with the notes: three wrong with labels, one without. On the role side an LLM categorised 30 sampled "
             "utterance errors; most are short back-channels.")


def s_demo(prs):
    s = base(prs, "LIVE DEMO", "Text or audio in, roles and SOAP note out")
    steps = ["Paste a conversation with speakers marked only as A and B.",
             "The classifier labels A as Doctor and B as Patient; the transcript is coloured with each "
             "speaker's probability.",
             "The SOAP note appears; with the checkbox on, the note without roles is shown next to it.",
             "Upload or record audio: WhisperX and pyannote produce the transcript first.",
             "A four-line dialogue shows the warning: too short for a reliable role decision."]
    tf = textbox(s, 0.8, 1.75, 7.4, 4.6).text_frame
    for i, t in enumerate(steps):
        para(tf, i == 0, [(f"{i + 1}   ", BODY_FONT, 15, True, TEAL), (t, BODY_FONT, 14, False, INK)],
             space_after=12, line_spacing=1.1)
    card(s, 8.6, 1.75, 4.15, 4.6, fill=INK)
    tb = textbox(s, 8.85, 1.9, 3.7, 4.3)
    para(tb.text_frame, True, [("IF THE LIVE DEMO FAILS", BODY_FONT, 12, True, MINT)])
    para(tb.text_frame, False, [("Appendix A7 holds a screenshot of the roles view.", BODY_FONT, 13, False, WHITE)],
         space_before=6, line_spacing=1.1)
    para(tb.text_frame, False, [("If the LLM cannot be reached, the demo shows a sample note and says so.",
                                 BODY_FONT, 13, False, WHITE)], space_before=10, line_spacing=1.1)
    para(tb.text_frame, False, [(REPO, BODY_FONT, 12, True, MINT)], space_before=14)
    notes(s, "Slide 13 (~1 min 30 s, Akif): Open the gradio.live link started about 15 minutes earlier "
             "(app/demo_colab.ipynb). Paste app/demo_metin.txt, run, show roles and probabilities, then the note; "
             "tick the without-roles box. If it fails, go to appendix A7.")


def s_conclusion(prs, d):
    roles = d["roles"]["results"]["tfidf_lr"]["test"]
    q = d["diff"][("Qwen2.5-7B", "predicted - rolsuz", "rouge1")]
    s = base(prs, "CONCLUSION AND LIMITATIONS", "Roles are easy to recover but do not help the note")
    utt = d["roles"]["results"]["utterance_tfidf_lr"]["test"]["accuracy"]
    pooled = d["roles"]["results"]["utterance_model_speaker_mean"]["test"]["accuracy"]
    cols = [("ANSWER", TEAL, [f"No. With labels, ROUGE-1 is {abs(q[0]):.3f} lower for Qwen2.5-7B (real) and not "
                              "measurably different for Qwen3.5-9B."]),
            ("SUPPORTED", TEAL, [f"The doctor is found from text alone in {pct(roles['accuracy'])} of test encounters.",
                                 f"Roles must be decided per speaker: {pct(utt)} of single utterances are right, "
                                 f"but averaged per speaker {pct(pooled)} of encounters."]),
            ("REFUTED / NOT TESTED", MINT, ["Refuted: labels raise ROUGE for these models with this prompt.",
                                            "Not tested: labels reduce who-said-what errors; turn structure alone "
                                            "(anonymous A/B) gives most of the gain."]),
            ("LIMITATIONS", MINT, ["English only; 40 dialogues; one prompt, two models. Roles scored on transcripts with speakers already "
                                   "separated; audio-to-note not scored end to end.",
                                   "ROUGE measures word overlap, not clinical correctness; no human quality rating."]),
            ("NEXT", TEAL2, ["Count who-said-what errors by hand (two people) and run the anonymous A/B condition.",
                             "Ask for a third-person summary in the prompt."])]
    pos = [(0.55, 1.65, 6.05), (6.75, 1.65, 6.05), (0.55, 3.45, 6.05), (6.75, 3.45, 6.05), (0.55, 5.25, 12.25)]
    for (x, y, w), (head, col, items) in zip(pos, cols):
        card(s, x, y, w, 1.65, accent=col)
        label(s, x + 0.25, y + 0.1, w - 0.4, head)
        lines(s, x + 0.25, y + 0.45, w - 0.4, 1.15, items, size=12, gap=4)
    notes(s, "Slide 14 (~1 min, Akif): The answer is no. Supported: roles can be recovered from text, and must be "
             "decided per speaker. Refuted: that labels raise ROUGE here. Not tested: whether labels reduce who-said-what "
             "errors, because the two-person checklist and the A/B condition were not done. That is our next step. Thank you; questions.")


# ------------------------------------------------------------------ appendix
def appendix(prs, code, title):
    return base(prs, f"APPENDIX {code}  ·  GRADED, NOT PRESENTED", title)


def a1_abstract(prs, d):
    q = d["diff"][("Qwen2.5-7B", "predicted - rolsuz", "rouge1")]
    q35 = d["diff"][("Qwen3.5-9B", "predicted - rolsuz", "rouge1")]
    roles = d["roles"]["results"]["tfidf_lr"]["test"]
    text = (f"Speech recognition with diarization separates speakers but does not say which one is the doctor. "
            f"We ask whether Doctor/Patient speaker labels improve the SOAP note an open LLM writes from a "
            f"transcript. MedScribe transcribes audio with WhisperX and pyannote, labels speakers with a TF-IDF + "
            f"logistic-regression classifier trained on ACI-Bench, and prompts Qwen2.5-7B or Qwen3.5-9B with a "
            f"frozen prompt. The classifier finds the doctor in {round(roles['accuracy'] * 40)} of 40 frozen test "
            f"encounters ({pct(roles['accuracy'])}). On the same {d['n_dialogues']} dialogues, labels from the "
            f"classifier change ROUGE-1 by {q[0]:+.3f} (95% CI {q[1]:+.3f} to {q[2]:+.3f}) with Qwen2.5-7B and by "
            f"{q35[0]:+.3f} ({q35[1]:+.3f} to {q35[2]:+.3f}) with Qwen3.5-9B. A repeated Qwen2.5-7B run gave a similar "
            f"result. For prompt-only note generation with these models, speaker labels do not improve the note as measured by ROUGE; "
            f"whether they reduce who-said-what errors remains untested.")
    assert len(text.split()) <= 150, len(text.split())
    s = appendix(prs, "A1", "Abstract")
    card(s, 0.55, 1.65, 12.25, 5.25)
    tb = textbox(s, 0.9, 1.9, 11.6, 4.8)
    para(tb.text_frame, True, [(text, BODY_FONT, 16, False, INK)], line_spacing=1.25)
    para(tb.text_frame, False, [(f"{len(text.split())} words", BODY_FONT, 11, False, MUTED)], space_before=12)


def a2_notes(prs, d):
    s = appendix(prs, "A2", "Full results (1/3): note experiment, all conditions")
    head = ["Model · input", "R-1 mean ± sd", "R-1 95% CI", "R-2 mean ± sd", "R-L mean ± sd", "note/transcr.",
            "1st-person S", "residue"]
    rows = [head]
    for model in ("Qwen2.5-7B", "Qwen3.5-9B"):
        for cond in ("rolsuz", "rollu", "predicted"):
            r = d["notes"][(model, cond)]
            m1, s1, lo, hi = mean_ci(r, "rouge1")
            m2, s2, _, _ = mean_ci(r, "rouge2")
            ml, sl, _, _ = mean_ci(r, "rougeL")
            rows.append([f"{model} · {COND[cond]}", f"{m1:.3f} ± {s1:.3f}", f"[{lo:.3f}, {hi:.3f}]",
                         f"{m2:.3f} ± {s2:.3f}", f"{ml:.3f} ± {sl:.3f}",
                         f"{st.mean(float(x['ratio']) for x in r):.0%}",
                         f"{st.mean(int(x['first_person']) for x in r):.2f}",
                         f"{st.mean(int(x['asr_markers']) for x in r):.2f}"])
    table(s, 0.55, 1.6, [3.3, 1.45, 1.45, 1.45, 1.45, 1.15, 1.0, 1.0], rows, row_h=0.42, size=10)
    small(s, 0.55, 4.7, 12.2, 2.3, [
        [("Dev: ", True), ("none — the note experiment has no dev split; the prompt was tried on 3 ACI-Bench train "
                           "dialogues (D2N050, D2N053, D2N060: mean R-1 0.479 with labels vs 0.481 without) and "
                           "then frozen.", False)],
        [("Hyperparameters: ", True), ("Qwen2.5-7B-Instruct and Qwen3.5-9B (thinking off), 4-bit (bitsandbytes), "
                                       "greedy decoding, max 1,500 new tokens (retry 2,500), prompt notes/istem_v1.txt, "
                                       "JSON output S/O/A/P.", False)],
        [("Compute: ", True), ("Google Colab T4 (16 GB); about 1 hour per model for 120 notes.", False)],
        [("Second Qwen2.5-7B run ", True), ("(another transformers version), R-1 " + RUN1 + ". Same conclusion.", False)],
        "Residue counts include ordinary contractions. Per-note values and all contrasts: results/kisi3_final_notes.csv, .md.",
    ], size=11, gap=4)


def a2_roles(prs, d):
    r = d["roles"]["results"]
    b = d["bert"]["bert_summary"]
    s = appendix(prs, "A2", "Full results (2/3): roles and ASR, dev and test")

    def acc(k, split):
        v = r[k][split]
        return f"{v['accuracy'] * 100:.1f}% [{v['ci95'][0] * 100:.1f}, {v['ci95'][1] * 100:.1f}]"

    def rng(x):
        return f"{x['mean'] * 100:.1f}% ({x['min'] * 100:.1f}–{x['max'] * 100:.1f})"

    rows = [["Role system (ACI-Bench)", "Dev (20)", "Test (40)"],
            ["Rule: first speaker is the doctor", acc("first_speaker", "dev"), acc("first_speaker", "test")],
            ["Rule: higher rate of “you” words", acc("you_ratio", "dev"), acc("you_ratio", "test")],
            ["TF-IDF + LR, pooled per speaker (ours)", acc("tfidf_lr", "dev"), acc("tfidf_lr", "test")],
            ["TF-IDF + LR, per utterance (utterance acc.)", acc("utterance_tfidf_lr", "dev"),
             acc("utterance_tfidf_lr", "test")],
            ["TF-IDF + LR, per utterance, averaged per speaker", acc("utterance_model_speaker_mean", "dev"),
             acc("utterance_model_speaker_mean", "test")],
            ["BERT-base, per utterance, 3 seeds (utt. acc.)", rng(b["dev"]["utterance"]), rng(b["test"]["utterance"])],
            ["BERT-base, averaged per speaker, 3 seeds *", rng(b["dev"]["speaker_mean"]), rng(b["test"]["speaker_mean"])]]
    table(s, 0.55, 1.6, [4.3, 2.3, 2.3], rows, row_h=0.375, size=10.5, bold_rows=(3,))
    pm = d["primock"]["A_full_transcript_speaker_accuracy"]["assign_roles"]
    asr = {}
    for m, rows_ in d["asr"].items():
        asr[m] = (sum(int(x["dogru_n"]) for x in rows_), sum(int(x["cumle"]) for x in rows_), len(rows_))
    same = {x["muayene"] for x in d["asr"]["medium"]}
    sub = [x for x in d["asr"]["small"] if x["muayene"] in same]
    sm10 = 100 * sum(int(x["dogru_n"]) for x in sub) / sum(int(x["cumle"]) for x in sub)
    card(s, 9.65, 1.6, 3.15, 3.0, accent=MINT)
    label(s, 9.85, 1.72, 2.9, "ASR + DIARIZATION (PRIMOCK57)")
    def spread(rows_, key="dogruluk"):
        v = [float(x[key]) for x in rows_]
        return f"[{min(v) * 100:.1f}–{max(v) * 100:.1f}]"

    with open(R("results", "kisi1_wer_small.csv"), encoding="utf-8") as f:
        wer_rows = list(csv.DictReader(f))
    small(s, 9.85, 2.05, 2.85, 2.5, [
        *[f"Whisper {m}: {c / t * 100:.1f}% {spread(d['asr'][m])} speaker accuracy, {c:,}/{t:,} utterances, "
          f"{k} consultations" for m, (c, t, k) in asr.items()],
        f"Whisper small on the same 10: {sm10:.1f}% {spread(sub)}",
        f"Word error rate (small, 20): {pct(wer()[0])} {spread(wer_rows, 'wer')} raw, about {pct(wer()[1], 0)} with ok = okay",
        f"Roles out of domain: {pm['accuracy'] * 100:.0f}% of {pm['n']} PriMock57 consultations",
        "[ ] = lowest–highest consultation",
    ], size=9.5, gap=3)
    hp = d["bert"]["hyperparameters"]
    small(s, 0.55, 4.75, 12.2, 2.2, [
        [("TF-IDF + LR: ", True), ("word 1–2-grams (max 30k) + char 3–5-grams (max 50k), min_df 2, logistic "
                                   "regression with balanced classes; CPU, seconds to train.", False)],
        [("BERT-base-uncased: ", True), (f"lr {hp['lr']}, {hp['epochs']} epochs, batch {hp['batch']}, max_len "
                                         f"{hp['max_len']}, warmup {hp['warmup']}, weight decay {hp['weight_decay']}, "
                                         f"seeds {hp['seeds']}; Apple MPS.", False)],
        [("* Correction: ", True), ("D2N076 (dev) and D2N099 (test) have no patient lines left, and the BERT script counts such "
                                    "encounters as wrong. On encounters with both speakers BERT and our model tie: 18/19 dev, "
                                    "38/39 test.", False)],
        [("ASR: ", True), ("WhisperX small (and medium) + alignment, pyannote speaker-diarization-community-1, "
                           "pretrained, no training; Colab T4.", False)],
        "CIs: encounter bootstrap, 2,000 resamples, seed 0. Details: results/kisi4_role_eval.json, "
        "kisi2_bert_role_eval.json, kisi2_primock_role_eval.json, kisi1_eval_*.csv.",
    ], size=10.5, gap=4)


def a2_robust(prs, d):
    pm = d["primock"]
    cv = json.load(open(R("results", "kisi2_role_metrics.json")))
    s = appendix(prs, "A2", "Full results (3/3): role robustness")

    def acc(v):
        return f"{v['accuracy'] * 100:.1f}% [{v['ci95'][0] * 100:.1f}, {v['ci95'][1] * 100:.1f}], n = {v['n']}"

    A, B, B2, C, D = (pm[k] for k in ("A_full_transcript_speaker_accuracy", "B_first_minutes", "B2_first_utterances",
                                      "C_simulated_diarization_5min", "D_real_asr_output"))
    rows = [["PriMock57, our model unless noted", "Consultations correct [95% CI]"],
            ["Full transcript", acc(A["assign_roles"])],
            ["Full transcript, rule: first speaker", acc(A["first_speaker"])],
            ["Full transcript, rule: higher “you” rate", acc(A["you_ratio"])]]
    rows += [[f"First {k.split('_')[0]} min", acc(v)] for k, v in B.items()]
    rows += [[f"First {k.split('_')[0]} utterances", acc(v)] for k, v in B2.items()]
    table(s, 0.55, 1.6, [3.6, 3.6], rows, row_h=0.34, size=10)
    sim = [["Simulated diarization errors, 20 seeds", "Doctor found, mean (min)", "Utterance role acc., mean (min)"]]
    sim += [[f"{k} the measured error rate", f"{C[k]['mapping_accuracy_mean'] * 100:.1f}% ({C[k]['mapping_accuracy_min'] * 100:.1f})",
             f"{C[k]['utterance_role_accuracy_mean'] * 100:.1f}% ({C[k]['utterance_role_accuracy_min'] * 100:.1f})"] for k in C if re.fullmatch(r"\d+x", k)]
    table(s, 8.0, 1.6, [1.95, 1.4, 1.45], sim, row_h=0.46, size=9.5)
    g, h = cv["group_5fold"], cv["holdout"]
    small(s, 8.0, 4.2, 4.8, 2.7, [
        [("Real ASR output: ", True), (f"one recording, {D['utterance_role_accuracy'] * 100:.1f}% of "
                                       f"{D['segments_with_gold']} segments; both speakers mapped correctly.", False)],
        [("ACI-Bench train, 5-fold by encounter: ", True), (f"{g['accuracy_mean'] * 100:.1f}% ± "
                                                            f"{g['accuracy_std'] * 100:.1f}.", False)],
        [("Internal hold-out: ", True), (f"{h['accuracy'] * 100:.0f}% of 28 speaker documents.", False)],
        "Flip probability in the simulation is capped at 50%.",
    ], size=10.5, gap=5)


def a3_changes(prs, d):
    q, q35 = (d["diff"][(m, "rollu - rolsuz", "rouge1")] for m in ("Qwen2.5-7B", "Qwen3.5-9B"))
    s = appendix(prs, "A3", "Changes since the mid-project (1/2): then vs now")
    rows = [["", "Mid-project (Nov 11)", "Final"],
            ["Question", "Do speaker labels improve the note?", "unchanged"],
            ["Data (notes)", "3 exploratory train dialogues", "40 frozen ACI-Bench test dialogues, 2,032 utterances"],
            ["Conditions", "gold labels, no labels", "gold labels, no labels, labels from our classifier"],
            ["Models", "Qwen2.5-7B-Instruct, 4-bit", "+ Qwen3.5-9B, 4-bit, thinking off; same frozen prompt"],
            ["Notes", "6", "240"],
            ["Statistics", "none (n = 3)", "paired bootstrap over dialogues, 2,000 resamples, seed 0"],
            ["Result (ROUGE-1)", "flat: 0.479 with vs 0.481 without",
             f"Qwen2.5 {q[0]:+.3f} [{q[1]:+.3f}, {q[2]:+.3f}]; Qwen3.5 {q35[0]:+.3f} [{q35[1]:+.3f}, {q35[2]:+.3f}]"],
            ["Roles", "TF-IDF + LR vs simple rules", "+ BERT (3 seeds), PriMock57 out of domain, 30-error review"],
            ["Demo", "pasted text", "+ audio input, with/without-roles comparison, warnings"]]
    table(s, 0.55, 1.6, [1.9, 4.1, 6.25], rows, row_h=0.44, size=11)
    small(s, 0.55, 6.2, 12.2, 0.8, [[("Mid-project feedback: ", True), (FEEDBACK, False)]], size=12)
    s = appendix(prs, "A3", "Changes since the mid-project (2/2): plan vs done")
    rows = [["Mid-project plan", "Final"],
            ["With/without labels on the 40 frozen test dialogues; ROUGE + BERTScore",
             "Done with ROUGE; BERTScore dropped (model download stalled)"],
            ["Anonymous A/B labels as a third condition", "Not run"],
            ["Attribution-error checklist, 2 people label 10 notes", "Not done; automatic checks and spot reading only"],
            ["BERT role classifier vs TF-IDF on the frozen test", "Done (3 seeds)"],
            ["Hand-check 30 utterance errors", "Categorised by an LLM (Claude) in context"],
            ["Roles on diarized ASR output", "One recording only, plus simulated diarization noise"],
            ["Predicted vs gold roles into the note", "Done"],
            ["Audio input in the demo; report skeleton", "Done"]]
    table(s, 0.55, 1.6, [6.3, 5.95], rows, row_h=0.46, size=11)


def a4_references(prs):
    refs = [l.split(". ", 1)[1].strip() for l in open(R("REFERENCES.md"), encoding="utf-8")
            if re.match(r"^\d+\. ", l)]
    half = (len(refs) + 1) // 2
    for i, chunk in enumerate((refs[:half], refs[half:])):
        s = appendix(prs, "A4", f"References ({i + 1}/2)")
        small(s, 0.55, 1.6, 12.2, 5.4, [f"[{j + 1 + i * half}] {t.replace('*', '')}" for j, t in enumerate(chunk)],
              size=10.5, gap=7)


def a5_repro(prs):
    s = appendix(prs, "A5", "Reproducibility")
    small(s, 0.55, 1.6, 12.2, 5.3, [
        [("Repository: ", True), ("https://" + REPO, False)],
        [("Main results table, one command (from the saved notes):", True)],
        "    python -m notes.eval_final --notes-dir notes/final_outputs notes/final_outputs_qwen35 && python -m app.build_final_deck",
        "    → means and Δ in results/kisi3_final_notes.md; row CIs and slide 10 in results/Team17_FinalPresentation.pptx",
        [("Regenerate the notes (GPU, Colab T4): ", True),
         ("python -m notes.run_final --model qwen2.5 --force  and  --model qwen3.5 --force  (notes/colab_final.ipynb)", False)],
        [("Role results: ", True), ("python -m roles.train_roles, then python -m eval.role_eval; BERT: python -m eval.bert_role_eval; "
                                   "PriMock57: python -m eval.primock_role_eval", False)],
        [("This deck and the report: ", True), ("python -m app.build_final_deck · python report/build_report.py", False)],
        [("Seeds: ", True), ("bootstrap 0 (2,000 resamples); BERT 0, 1, 2; logistic regression 42; diarization noise 0–19; note decoding greedy "
                             "(no sampling).", False)],
        [("Library versions: ", True), ("Python 3.12.4; numpy 2.5.4, scipy 1.18.1, scikit-learn 1.9.1, "
                                        "rouge-score 0.1.2, python-pptx 1.0.2 (requirements.txt); transformers "
                                        "≥ 5.27 + bitsandbytes for the LLMs and whisperx + pyannote.audio on Colab (exact versions not recorded).", False)],
        [("Frozen inputs: ", True), ("roles/predicted/test/*.json (40 dialogues), notes/istem_v1.txt (prompt).", False)],
    ], size=12, gap=8)


def a6_contrib(prs):
    contrib = {r[0]: r[2] for r in md_table(("report", "sections", "09_contributions.md"))}
    ai = {r[0]: r[1] for r in md_table(("report", "sections", "09b_ai_use.md"))}
    s = appendix(prs, "A6", "Contributions and AI use")
    y = 1.55
    for name, _ in TEAM:
        card(s, 0.55, y, 12.25, 1.3)
        tb = textbox(s, 0.75, y + 0.06, 11.9, 1.2)
        para(tb.text_frame, True, [(name, BODY_FONT, 11.5, True, TEAL2), ("   " + contrib.get(name, "none"),
                                                                           BODY_FONT, 10, False, INK)])
        para(tb.text_frame, False, [("AI use: ", BODY_FONT, 9.5, True, MUTED),
                                    (ai.get(name, "none"), BODY_FONT, 9.5, False, MUTED)], space_before=3,
             line_spacing=1.02)
        y += 1.38
    small(s, 0.55, 7.05, 12, 0.3, ["Slide numbers in the AI-use rows refer to the earlier deck: slide 4 is now 5, "
                                   "5–6 are now 6–7."], size=9)


def a7_demo(prs):
    s = appendix(prs, "A7", "Demo backup screenshot")
    s.shapes.add_picture(R("report", "figures", "demo_roles_warning.png"), Inches(0.55), Inches(1.6),
                         width=Inches(7.3))
    small(s, 8.2, 1.7, 4.6, 3, ["Real role classifier on a four-utterance conversation. The interface is in "
                                "Turkish: Doktor = Doctor, Hasta = Patient. The warning above the transcript says that role "
                                "decisions on dialogues shorter than ten utterances are unreliable."], size=12)


# ------------------------------------------------------------------ main
def main():
    d = load()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s_title(prs, d)              # 1  0:40   title, RQ, "no"
    s_motivation(prs)            # 2  1:00   motivation, related work
    s_data(prs, d)               # 3  1:00   data
    s_method(prs)                # 4  0:45   method as implemented
    s_asr(prs)                   # 5  0:45   Alp
    s_roles_method(prs)          # 6  0:45   Yusuf
    s_roles_results(prs)         # 7  1:00   Yusuf
    s_notes_design(prs)          # 8  1:00   Ali: baseline vs method, the one change
    s_eval(prs, d)               # 9  0:45   evaluation setup
    s_main_results(prs, d)       # 10 1:15   main results
    s_notes_results(prs)         # 11 1:15   Ali (research lead): second model, predicted labels
    s_errors(prs, d)             # 12 1:15   error analysis
    s_demo(prs)                  # 13 1:30   live demo
    s_conclusion(prs, d)         # 14 1:00   conclusion, limitations      ≈ 14 min
    a1_abstract(prs, d)
    a2_notes(prs, d)
    a2_roles(prs, d)
    a2_robust(prs, d)
    a3_changes(prs, d)
    a4_references(prs)
    a5_repro(prs)
    a6_contrib(prs)
    a7_demo(prs)
    for i, s in enumerate(prs.slides, 1):
        tb = textbox(s, 12.45, 7.08, 0.7, 0.3)
        para(tb.text_frame, True, [(str(i), BODY_FONT, 10, False, MUTED)], align=PP_ALIGN.RIGHT)
    out = R("results", "Team17_FinalPresentation.pptx")
    prs.save(out)
    print("->", out, len(prs.slides._sldIdLst), "slides (14 talk + appendix)")


if __name__ == "__main__":
    main()
