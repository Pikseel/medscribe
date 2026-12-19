"""MedScribe final presentation deck (CSE 484, Dec 2026) — Kişi 4 (Akif).

10-minute talk + 3 minutes Q&A (syllabus, Phase 3). Kişi 4 writes the opening, the system,
the demo and the conclusion; every module's own slides are slots that their owner fills:

    slide 4      Kişi 1 (Alp)    ASR + diarization
    slides 5-6   Kişi 2 (Yusuf)  role classification
    slides 7-8   Kişi 3 (Ali)    note generation and the role-label ablation

To fill a slot, replace the slot slide with your own (for example a function in your
folder's build_slides.py, as at mid-project) and call it in place of `slot(...)` below.
Numbers on Kişi 4's slides are read from results/ at build time.

    python -m app.build_final_deck   ->  results/Team17_FinalPresentation.pptx
"""
import csv
import json
import re
import statistics as st

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from app.build_deck import R, base, card, label, lines, notes, pct, stat
from notes.build_slides import (BG, BODY_FONT, INK, MINT, MUTED, SOFT, TEAL, TEAL2, TITLE_FONT,
                                WHITE, para, rect, textbox)

TEAM = ["Alp Enes Şeker", "Yusuf Eren Nalbant", "Ali Iskif", "Mehmet Akif Çavuş"]
REPO = "github.com/Pikseel/medscribe"
QWEN = {"Qwen/Qwen2.5-7B-Instruct": "Qwen2.5-7B", "Qwen/Qwen3.5-9B": "Qwen3.5-9B"}


# ------------------------------------------------------------------ data
def load():
    roles = json.load(open(R("results", "kisi4_role_eval.json")))["results"]["tfidf_lr"]["test"]
    rows = list(csv.DictReader(open(R("results", "kisi3_final_notes.csv"))))
    means = {}
    for r in rows:
        means.setdefault((QWEN[r["model"]], r["condition"]), []).append(float(r["rouge1"]))
    means = {k: st.mean(v) for k, v in means.items()}
    # paired bootstrap CIs exactly as Kişi 3 reported them
    md = open(R("results", "kisi3_final_notes.md"), encoding="utf-8").read()
    ci = {}
    for model, diff, lo, hi in re.findall(
            r"\| (Qwen/[^|]+?) \| rollu - rolsuz \| rouge1 \| ([+-]\d\.\d+) \| \[([+-]\d\.\d+), ([+-]\d\.\d+)\] \|", md):
        ci[QWEN[model]] = (float(diff), float(lo), float(hi))
    assert set(ci) == set(QWEN.values()), "rollu - rolsuz rouge1 rows not found in kisi3_final_notes.md"
    n = len({r["dialogue_id"] for r in rows})
    return roles, means, ci, n


def hide(slide):
    slide._element.set("show", "0")


# ------------------------------------------------------------------ Kişi 4 slides
def s_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, fill=INK)
    tb = textbox(s, 0.7, 0.5, 12, 0.35)
    para(tb.text_frame, True, [("CSE 484 FINAL PROJECT  ·  TEAM 17", BODY_FONT, 12, True, MINT)])
    tb = textbox(s, 0.7, 1.25, 12, 1.0)
    para(tb.text_frame, True, [("MedScribe", TITLE_FONT, 54, True, WHITE)])
    tb = textbox(s, 0.7, 2.3, 11.5, 0.8)
    para(tb.text_frame, True, [("From a doctor–patient conversation to a SOAP note: speech recognition, "
                                "speaker roles and an LLM", BODY_FONT, 18, False, SOFT)], line_spacing=1.1)
    rect(s, 0.7, 3.55, 11.9, 1.55, fill=TEAL, radius=0.04)
    tb = textbox(s, 1.0, 3.68, 11.4, 1.35)
    para(tb.text_frame, True, [("RESEARCH QUESTION", BODY_FONT, 12, True, WHITE)])
    para(tb.text_frame, False, [("Do Doctor / Patient speaker labels improve the SOAP note "
                                 "an LLM writes from a transcript?", TITLE_FONT, 25, True, WHITE)],
         space_before=6, line_spacing=1.05)
    x = 0.7
    for name in TEAM:
        rect(s, x, 6.2, 2.85, 0.5, fill=TEAL2, radius=0.5)
        tb = textbox(s, x, 6.2, 2.85, 0.5, anchor=MSO_ANCHOR.MIDDLE)
        para(tb.text_frame, True, [(name, BODY_FONT, 12, True, WHITE)], align=PP_ALIGN.CENTER)
        x += 3.0
    notes(s, "Slide 1 (~30 s, Akif): Team 17, MedScribe. We turn a recorded consultation into a "
             "SOAP note, and we use the system to ask one question: does knowing who is the doctor "
             "and who is the patient help the LLM write the note?")


def s_problem(prs):
    s = base(prs, "WHY SPEAKER ROLES", "Diarization says who spoke, not who is the doctor")
    cards = [
        ("THE TASK", "A SOAP note: Subjective (what the patient reports), Objective (findings), "
                     "Assessment, Plan. Writing it takes a large share of a clinician's day."),
        ("THE GAP", "ASR + diarization give SPEAKER_00 and SPEAKER_01. Nothing in the transcript "
                    "says which one is the doctor."),
        ("WHY IT SHOULD MATTER", "“Do you have chest pain?” “No.” is a negative finding, not a "
                                 "complaint. Who said what separates S from A and P."),
    ]
    x = 0.55
    for head, body in cards:
        card(s, x, 1.75, 3.95, 2.55, accent=TEAL)
        label(s, x + 0.25, 1.9, 3.5, head)
        lines(s, x + 0.25, 2.3, 3.5, 1.9, [body], size=15, gap=0)
        x += 4.15
    card(s, 0.55, 4.6, 12.25, 2.0, fill=WHITE)
    label(s, 0.8, 4.75, 11.8, "SAME TRANSCRIPT, TWO INPUTS TO THE LLM (OUR EXPERIMENT)")
    lines(s, 0.8, 5.15, 5.8, 1.4, [[("With roles", True)], "Doctor: any fever?", "Patient: no."],
          size=16, gap=3)
    lines(s, 6.8, 5.15, 5.8, 1.4, [[("Without roles", True)], "any fever?", "no."], size=16, gap=3)
    notes(s, "Slide 2 (~45 s, Akif): Diarization only tells us that two people spoke. For a note, "
             "the doctor's question and the patient's answer play different roles. So we train a "
             "classifier that labels the speakers, and we test whether the labels help the LLM.")


def s_system(prs):
    s = base(prs, "SYSTEM", "Four modules, one shared JSON format")
    s.shapes.add_picture(R("report", "figures", "pipeline.png"), Inches(0.55), Inches(1.65), width=Inches(12.2))
    owners = [("1 · ASR + diarization", "Alp", "pretrained (WhisperX, pyannote)"),
              ("2 · Speaker roles", "Yusuf", "trained by us (TF-IDF + LR)"),
              ("3 · SOAP note", "Ali", "prompted LLM, frozen prompt"),
              ("4 · Demo + integration", "Akif", "Gradio, text or audio, Colab T4")]
    x = 0.55
    for mod, who, how in owners:
        card(s, x, 4.75, 2.95, 1.45, accent=MINT)
        tb = textbox(s, x + 0.2, 4.85, 2.65, 1.3)
        para(tb.text_frame, True, [(mod, BODY_FONT, 13, True, INK)])
        para(tb.text_frame, False, [(who, BODY_FONT, 12, True, TEAL)], space_before=4)
        para(tb.text_frame, False, [(how, BODY_FONT, 11, False, MUTED)], space_before=2)
        x += 3.08
    tb = textbox(s, 0.55, 6.4, 12.2, 0.6)
    para(tb.text_frame, True, [("Each module is one Python function that reads and writes the same JSON dialogue; "
                                "mocks let every member build and test alone, and the real modules replaced "
                                "them one import at a time.", BODY_FONT, 12, False, MUTED)], line_spacing=1.1)
    notes(s, "Slide 3 (~45 s, Akif): Audio goes through WhisperX and pyannote, the role classifier "
             "labels the speakers, the LLM writes the note, and the Gradio demo shows everything. "
             "Text input skips the ASR step. One JSON format connects all modules, so each of us "
             "could work alone against mocks.")


def s_demo(prs):
    s = base(prs, "LIVE DEMO", "Text or audio in, roles and SOAP note out")
    steps = ["Paste a conversation with speakers marked only as A and B.",
             "The classifier labels A as Doctor and B as Patient; the transcript is coloured with "
             "each speaker's probability.",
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
    para(tb.text_frame, False, [("The next hidden slides hold screenshots of every step from a "
                                 "Colab run.", BODY_FONT, 13, False, WHITE)], space_before=6, line_spacing=1.1)
    para(tb.text_frame, False, [("Without an LLM the demo does not crash: it shows a sample note and "
                                 "says so.", BODY_FONT, 13, False, WHITE)], space_before=10, line_spacing=1.1)
    para(tb.text_frame, False, [(REPO, BODY_FONT, 12, True, MINT)], space_before=14)
    notes(s, "Slide 9 (~2 min, Akif): Open the gradio.live link prepared before the session "
             "(Colab started about 15 minutes earlier, app/demo_colab.ipynb). Paste app/demo_metin.txt, "
             "run, point at the roles and probabilities, then at one symptom in the correct SOAP "
             "section. Tick the without-roles box to show both notes. If anything fails: 'let me show "
             "the output we recorded' and go to the hidden slides.")


def s_backup(prs):
    s = base(prs, "BACKUP · DEMO SCREENSHOTS", "Roles and the short-dialogue warning")
    s.shapes.add_picture(R("report", "figures", "demo_roles_warning.png"), Inches(0.8), Inches(1.7),
                         height=Inches(5.2))
    hide(s)
    s = base(prs, "BACKUP · DEMO SCREENSHOTS", "Note with roles vs without roles (Colab, real LLM)")
    card(s, 0.8, 1.7, 11.7, 5.2)
    tb = textbox(s, 1.1, 3.9, 11.1, 0.8, anchor=MSO_ANCHOR.MIDDLE)
    para(tb.text_frame, True, [("TODO (Kişi 4): screenshot from the Colab run goes here",
                                BODY_FONT, 16, True, MUTED)], align=PP_ALIGN.CENTER)
    hide(s)


def s_conclusion(prs, roles, means, ci, n):
    s = base(prs, "ANSWER", "Roles are easy to recover but do not help the note")
    q25, q35 = ci["Qwen2.5-7B"], ci["Qwen3.5-9B"]
    stat(s, 0.7, 1.75, pct(roles["accuracy"]), f"of {roles['n_encounters']} held-out encounters: doctor "
         "identified from text alone (roles module)", w=3.8, size=40)
    stat(s, 4.75, 1.75, f"{q25[0]:+.3f}", f"ROUGE-1 with minus without labels, Qwen2.5-7B, "
         f"95% CI [{q25[1]:+.3f}, {q25[2]:+.3f}]", w=3.8, size=40)
    stat(s, 8.8, 1.75, f"{q35[0]:+.3f}", f"same for Qwen3.5-9B, 95% CI [{q35[1]:+.3f}, {q35[2]:+.3f}]: "
         "no measurable effect", w=3.8, size=40)
    card(s, 0.55, 3.75, 6.05, 3.15, accent=TEAL)
    label(s, 0.8, 3.9, 5.6, "WHAT WE LEARNED")
    lines(s, 0.8, 4.3, 5.6, 2.5, [
        f"On {n} test dialogues, labels lowered ROUGE for the smaller model and made no "
        "difference for the larger one.",
        "With labels the input looks like a dialogue to continue: the smaller model sometimes "
        "copies it in the first person.",
        "The roles still help the reader: a clinician can check who said what.",
    ], size=12.5, gap=8)
    card(s, 6.75, 3.75, 6.05, 3.15, accent=MINT)
    label(s, 7.0, 3.9, 5.6, "LIMITS AND NEXT STEP")
    lines(s, 7.0, 4.3, 5.6, 2.5, [
        "English only; 40 dialogues, one generation each; ROUGE measures overlap, not clinical "
        "correctness.",
        "Next: change the prompt (ask for a third-person summary) instead of the input format.",
        "Generated notes are drafts for a clinician to check.",
    ], size=12.5, gap=8)
    notes(s, "Slide 10 (~1 min, Akif): The answer to our question is no. Roles are easy to recover, "
             "but giving them to the LLM did not improve the note: worse ROUGE for Qwen2.5, no change "
             "for Qwen3.5. The labels change how the smaller model writes. The fix is in the prompt. "
             "The roles remain useful for the person who reads the transcript.")


def s_thanks(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, fill=INK)
    tb = textbox(s, 0.7, 2.3, 12, 1.2)
    para(tb.text_frame, True, [("Thank you · Questions?", TITLE_FONT, 44, True, WHITE)])
    tb = textbox(s, 0.7, 3.6, 12, 0.5)
    para(tb.text_frame, True, [(REPO, BODY_FONT, 18, True, MINT)])
    tb = textbox(s, 0.7, 6.3, 12, 0.5)
    para(tb.text_frame, True, [("  ·  ".join(TEAM), BODY_FONT, 13, False, SOFT)])


# ------------------------------------------------------------------ slots for the module owners
def slot(prs, owner, kicker, minutes, sources):
    s = base(prs, kicker, None)
    rect(s, 0.55, 1.2, 12.2, 5.7, fill=WHITE, line=SOFT, radius=0.03, line_w=2)
    tb = textbox(s, 0.9, 2.5, 11.5, 3.0)
    para(tb.text_frame, True, [(f"Slot for {owner}", TITLE_FONT, 30, True, MUTED)], align=PP_ALIGN.CENTER)
    para(tb.text_frame, False, [(f"about {minutes} of the 10-minute talk", BODY_FONT, 15, False, MUTED)],
         align=PP_ALIGN.CENTER, space_before=10)
    para(tb.text_frame, False, [("Results in the repo: " + sources, BODY_FONT, 12, False, MUTED)],
         align=PP_ALIGN.CENTER, space_before=18)
    notes(s, f"Slot: {owner} replaces this slide with their own (see the header of app/build_final_deck.py).")


# ------------------------------------------------------------------ main
def main():
    roles, means, ci, n = load()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s_title(prs)                                                                    # 1  0:30
    s_problem(prs)                                                                  # 2  0:45
    s_system(prs)                                                                   # 3  0:45
    slot(prs, "Kişi 1 · Alp", "SPEECH RECOGNITION AND DIARIZATION", "1 minute",
         "results/kisi1_eval_small.csv, kisi1_eval_medium.csv")                    # 4
    slot(prs, "Kişi 2 · Yusuf", "SPEAKER-ROLE CLASSIFICATION · METHOD", "1 minute",
         "roles/README.md, results/kisi2_*")                                        # 5
    slot(prs, "Kişi 2 · Yusuf", "SPEAKER-ROLE CLASSIFICATION · RESULTS", "1 minute",
         "results/kisi2_*, results/kisi4_role_eval.json")                          # 6
    slot(prs, "Kişi 3 · Ali", "NOTE GENERATION · ABLATION DESIGN", "1 minute",
         "notes/README.md, notes/istem_v1.txt")                                     # 7
    slot(prs, "Kişi 3 · Ali", "NOTE GENERATION · RESULTS", "1 minute",
         "results/kisi3_final_notes.md")                                            # 8
    s_demo(prs)                                                                     # 9  2:00
    s_backup(prs)                                                                   #    hidden
    s_conclusion(prs, roles, means, ci, n)                                          # 10 1:00
    s_thanks(prs)                                                                   # 11 Q&A
    out = R("results", "Team17_FinalPresentation.pptx")
    prs.save(out)
    print("->", out, len(prs.slides._sldIdLst), "slides (2 hidden)")


if __name__ == "__main__":
    main()
