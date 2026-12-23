"""Final-deck slides 5-6 (Kişi 2 · Yusuf): speaker-role classification.

Called from app/build_final_deck.py in place of the two Kişi 2 slots. Result numbers
are read from results/kisi2_*.json and results/kisi4_role_eval.json at build time.

    python -m app.build_final_deck
"""
import json

from app.build_deck import R, base, card, label, lines, notes, pct, stat, table
from notes.build_slides import (BODY_FONT, INK, MINT, MUTED, PP_ALIGN, TEAL, TITLE_FONT,
                                para, rect, textbox)

# Fixed properties of the trained model (roles/models/role_classifier.joblib is not in Git).
WORD_FEATURES, CHAR_FEATURES = 9_782, 16_751


def _load(name):
    with open(R("results", name), encoding="utf-8") as f:
        return json.load(f)


def s_roles_method(prs):
    counts = _load("kisi4_role_eval.json")["counts"]
    train, dev, test = counts["train"], counts["dev"], counts["test"]
    s = base(prs, "STEP 2  ·  SPEAKER ROLES  ·  METHOD", "Find the doctor from what each speaker says")
    steps = [
        ("1", "Group", "Join all utterances of one speaker into one document."),
        ("2", "Vectorise", "TF-IDF: word 1–2-grams and character 3–5-grams, "
                           f"{WORD_FEATURES + CHAR_FEATURES:,} features."),
        ("3", "Classify", "Balanced logistic regression gives P(Doctor) per speaker."),
        ("4", "Decide", "Exactly one Doctor per conversation: the speaker with the higher P(Doctor)."),
    ]
    x = 0.55
    for num, head, body in steps:
        card(s, x, 1.75, 2.95, 2.0, accent=TEAL)
        tb = textbox(s, x + 0.2, 1.88, 2.6, 1.8)
        para(tb.text_frame, True, [(f"{num}  ", TITLE_FONT, 20, True, TEAL), (head, BODY_FONT, 15, True, INK)])
        para(tb.text_frame, False, [(body, BODY_FONT, 12.5, False, INK)], space_before=5, line_spacing=1.08)
        x += 3.1

    card(s, 0.55, 4.0, 6.05, 2.85)
    label(s, 0.8, 4.15, 5.6, "WHAT THE MODEL LISTENS TO (HIGHEST-WEIGHTED WORDS)")
    lines(s, 0.8, 4.6, 5.6, 1.3, [
        [("Doctor:  ", True), ("“your”, “any”, “have you”, “go ahead”", False)],
        [("Patient:  ", True), ("“my”, “yes”, “no”, “'ve been”", False)],
    ], size=15, gap=9)
    lines(s, 0.8, 5.85, 5.6, 0.9, [
        "SPEAKER_00 / SPEAKER_01 is never a feature. Small model (1.1 MiB), runs on a CPU.",
    ], size=12.5, color=MUTED)

    card(s, 6.75, 4.0, 6.05, 2.85)
    label(s, 7.0, 4.15, 5.6, "DATA AND COMPARISON")
    lines(s, 7.0, 4.6, 5.6, 2.2, [
        f"ACI-Bench, split by encounter: {train['encounters']} train / {dev['encounters']} dev / "
        f"{test['encounters']} frozen test.",
        "Compared with BERT-base, fine-tuned on single utterances (3 seeds), and two simple rules.",
        "Out of domain: PriMock57, 57 consultations, no retraining.",
    ], size=13, gap=8)
    notes(s, "Slide 5 (~1 min, Yusuf): Diarization gives us two anonymous speakers, and my part decides "
             "which one is the doctor, from the text only. We join everything one speaker says, turn it "
             "into TF-IDF features and train a logistic regression. The words it learns make sense: "
             "doctors say 'your', 'any', 'have you'; patients say 'my', 'yes', 'no'. We then compare the "
             "two speakers, so there is always exactly one doctor. We train on "
             f"{train['encounters']} ACI-Bench encounters and keep {test['encounters']} as a frozen test. "
             "We compare with a fine-tuned BERT and two simple rules.")


def s_roles_results(prs):
    bert, rules, pm = _load("kisi2_bert_role_eval.json"), _load("kisi4_role_eval.json")["results"], \
        _load("kisi2_primock_role_eval.json")
    tf, summ = bert["tfidf_reference"], bert["bert_summary"]["test"]
    ours = tf["speaker_aggregated_tfidf_lr"]["test"]
    right = round(ours["accuracy"] * ours["n_encounters"])
    full = pm["A_full_transcript_speaker_accuracy"]
    n_pm = full["assign_roles"]["n"]
    pm_right = round(full["assign_roles"]["accuracy"] * n_pm)
    noise = pm["C_simulated_diarization_5min"]
    assert noise["4x"]["mapping_accuracy_min"] == 1

    s = base(prs, "STEP 2  ·  SPEAKER ROLES  ·  RESULTS", "The doctor is found; short dialogues are the risk")
    stats = [
        (f"{right}/{ours['n_encounters']}", "ACI-Bench test encounters correct "
         f"({pct(ours['accuracy'])}); the one error has swapped tags in the dataset"),
        (f"{pm_right}/{n_pm}", "PriMock57 consultations correct, without retraining"),
        ("4×", "the measured diarization error rate (simulated): the doctor is still always found"),
    ]
    x = 0.55
    for num, text in stats:
        card(s, x, 1.7, 3.95, 1.5)
        stat(s, x + 0.2, 1.78, num, text, w=3.6, size=28)
        x += 4.15

    label(s, 0.55, 3.4, 6.6, "ACI-BENCH FROZEN TEST, 40 ENCOUNTERS")
    rows = [
        ["System", "Per utterance", "Per speaker"],
        ["TF-IDF + LR, pooled (ours)", "–", pct(ours["accuracy"])],
        ["TF-IDF + LR, per utterance", pct(tf["utterance_tfidf_lr"]["test"]["accuracy"]),
         pct(tf["utterance_tfidf_speaker_mean"]["test"]["accuracy"])],
        ["BERT-base (3 seeds)", pct(summ["utterance"]["mean"]), pct(summ["speaker_mean"]["mean"]) + " *"],
        ["Rule: more “you”", "–", pct(rules["you_ratio"]["test"]["accuracy"])],
        ["Rule: first speaker", "–", pct(rules["first_speaker"]["test"]["accuracy"])],
    ]
    table(s, 0.55, 3.75, [3.3, 1.6, 1.6], rows, row_h=0.41, size=12, bold_rows=(1,))
    lines(s, 0.55, 6.33, 6.5, 0.7, [
        "* BERT's extra miss, D2N099, has no patient lines, so it cannot be scored fairly. On the 39 encounters "
        "with both speakers BERT and our model tie at 38, so we keep the small model.",
    ], size=11, color=MUTED)

    card(s, 7.35, 3.4, 5.45, 3.5)
    label(s, 7.6, 3.52, 5.0, "ACCURACY BY DIALOGUE LENGTH (PRIMOCK57)")
    b2 = pm["B2_first_utterances"]
    bx, bottom, height = 7.75, 6.22, 1.95
    for k in sorted(b2, key=lambda k: int(k.split("_")[0])):
        acc = b2[k]["accuracy"]
        rect(s, bx, bottom - height * acc, 0.65, height * acc, fill=MINT if acc >= 0.95 else TEAL)
        tb = textbox(s, bx - 0.15, bottom - height * acc - 0.29, 0.95, 0.27)
        para(tb.text_frame, True, [(pct(acc, 0), BODY_FONT, 12, True, INK)], align=PP_ALIGN.CENTER)
        tb = textbox(s, bx - 0.15, bottom + 0.03, 0.95, 0.27)
        para(tb.text_frame, True, [(k.split("_")[0], BODY_FONT, 12, False, INK)], align=PP_ALIGN.CENTER)
        bx += 0.97
    lines(s, 7.6, 6.52, 5.0, 0.3, ["first N utterances · below 10 the system shows a warning"],
          size=11, color=MUTED)
    notes(s, f"Slide 6 (~1 min, Yusuf): On the frozen test we find the doctor in {right} of "
             f"{ours['n_encounters']} encounters. The one error is a dataset error: in D2N114 the doctor "
             "and patient tags are swapped. BERT is slightly better on single utterances, "
             f"{pct(summ['utterance']['mean'])} against {pct(tf['utterance_tfidf_lr']['test']['accuracy'])}, "
             "but not on speakers, so we keep the small model. The simple 'you' rule is equally good here, "
             "so full conversations are an easy case. On PriMock57, which the model never saw, all "
             f"{n_pm} are correct. The real risk is length: with four utterances we get "
             f"{pct(b2['4_utts']['accuracy'], 0)}, with ten {pct(b2['10_utts']['accuracy'], 0)}, so the demo "
             "warns below ten. Diarization errors do not confuse the decision, even at four times the "
             "measured rate. Next, Ali shows whether these labels help the note.")
