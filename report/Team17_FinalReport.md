# MedScribe: Speaker-Role Detection and SOAP Note Generation from Doctor–Patient Conversations

**Team 17** — Alp Enes Şeker, Yusuf Eren Nalbant, Ali Iskif, Mehmet Akif Çavuş · CSE 484 Natural Language Processing with Deep Learning, Gebze Technical University, Fall 2026

## Abstract

Speech recognition with diarization separates speakers but does not say which one is the doctor. We ask whether Doctor/Patient speaker labels improve the SOAP note an open LLM writes from a transcript. MedScribe transcribes audio with WhisperX and pyannote, labels speakers with a TF-IDF + logistic-regression classifier trained on ACI-Bench, and prompts Qwen2.5-7B or Qwen3.5-9B with a frozen prompt. The classifier finds the doctor in 39 of 40 frozen test encounters (97.5%). On the same 40 dialogues, labels from the classifier change ROUGE-1 by −0.033 (95% CI −0.053 to −0.014) with Qwen2.5-7B and by +0.003 (−0.009 to +0.014) with Qwen3.5-9B. A repeated Qwen2.5-7B run gave a similar result. For prompt-only note generation with these models, speaker labels do not improve the note as measured by ROUGE; whether they reduce who-said-what errors remains untested.

## 1 Introduction

Writing the clinical note after a consultation is a large, repetitive part of a physician's work. A common structure for that note is SOAP: **S**ubjective (what the patient reports), **O**bjective (examination findings and measurements), **A**ssessment (the clinician's interpretation) and **P**lan (next steps). Recent work generates such notes directly from doctor–patient conversations (Krishna et al., 2021; Yim et al., 2023; Ben Abacha et al., 2023a), and large language models now make it possible to do this with a prompt instead of task-specific training.

An end-to-end system that starts from audio has a gap in the middle. Speech recognition and diarization (Radford et al., 2023; Bain et al., 2023; Bredin et al., 2020) produce a transcript in which the speakers are anonymous: `SPEAKER_00`, `SPEAKER_01`. Whether a symptom is *reported by the patient* or *asked about by the doctor* matters for a SOAP note: "Do you have chest pain?" followed by "No" is a negative finding, not a complaint. Who said what is exactly the information that separates the Subjective section from the clinician's own Assessment and Plan.

This leads to our research question:

> **Do Doctor/Patient speaker labels improve the SOAP note that an LLM writes from a transcript?**

To answer it we need speaker roles, so the project also has to produce them. Our contributions are:

1. **A speaker-role classifier** that labels each diarized speaker as Doctor or Patient from what they say, trained on ACI-Bench, compared against a fine-tuned BERT, and tested out of domain on PriMock57 and on real ASR output (Section 5).
2. **A controlled note experiment**: the same frozen prompt and model, run on the same dialogues with and without role labels, evaluated with automatic metrics and a manual reading (Section 6).
3. **A measured ASR + diarization front end** on PriMock57 consultations (Section 4).
4. **A working demo** that connects all three modules through one shared data format and runs from text or audio (Sections 3 and 7).

The project was narrowed after the proposal on the instructor's feedback: clinical NER, a Turkish dataset and fine-tuning a note generator were dropped in favour of one clear research question and a classifier we train ourselves.

## 2 Related Work

**Clinical note generation.** Krishna et al. (2021) generate SOAP notes from doctor–patient conversations with a modular approach: they first extract the utterances relevant to each section and then summarise them. Ben Abacha et al. (2023a) compare a range of models for clinical note generation from encounters, and the MEDIQA-Chat 2023 shared tasks (Ben Abacha et al., 2023b) benchmarked many systems on the same problem. Recent work adapts open models to the task. Brake and Schaaf (2024) compare a single model that writes the whole note with three models that write one section each, on 9,800 training encounters; the two designs differ by less than 1% ROUGE, while human reviewers judge the whole-note model more consistent on age, gender and body part, and an LLM judge agrees with them on age and gender but not on body part or coherence. Wang, H. et al. (2025) adapt LLaMA-2 13B with continued pre-training, supervised fine-tuning, reinforcement learning from AI feedback and RLHF until physicians rate the notes acceptable; their ROUGE is measured against notes written by the same model that teaches the policy, and the note format is fixed by clinicians beforehand. Our note module trains nothing: it uses a frozen prompt with an open 7B instruction-tuned model, which lets us isolate one input variable — whether speaker labels are shown — without an adaptation confound. The with/without-roles comparison is our ablation: prompt, model, decoding and dialogues are held fixed and only the input representation changes.

**Role-aware generation.** Roles have also been used on the generation side: NoteChat (Wang, J. et al., 2024) generates synthetic patient–physician dialogues from clinical notes with separate physician and patient role-play agents, and reports that role-specific prompts make the dialogue more realistic than a single LLM. That work varies the role of the generator; we vary whether the roles are visible to a note generator, holding its prompt fixed.

**Datasets.** ACI-Bench (Yim et al., 2023) provides full visit transcripts with `[doctor]` / `[patient]` tags and reference notes; we use it to train and test the role classifier and as input to the note experiment. PriMock57 (Papadopoulos Korfiatis et al., 2022) contains 57 mock primary-care consultations with separate doctor and patient audio channels and transcripts; we use it to measure diarization and to test the role classifier out of domain.

**Speech recognition and diarization.** Whisper (Radford et al., 2023) is a large weakly-supervised ASR model; WhisperX (Bain et al., 2023) adds word-level alignment and integrates speaker diarization from pyannote.audio (Bredin et al., 2020). Diarization separates speakers but assigns them arbitrary labels, which is the gap our role classifier fills.

## 3 System Overview

MedScribe is four independent modules connected by one data format (Figure 1).

![Pipeline](figures/pipeline.png)

*Figure 1. Pipeline. Every arrow passes the same JSON dialogue object; text input enters at step 2 with speakers written as `A:` / `B:`.*

**One function per module.** Each module is a single Python function:

| Module | Function | Fills |
|---|---|---|
| 1 ASR | `transcribe(audio_path) -> dialogue` | segments with `start`, `end`, `speaker`, `text` |
| 2 Roles | `assign_roles(dialogue) -> dialogue` | `role`, `role_prob` (probability the speaker is the doctor) |
| 3 Notes | `generate_note(dialogue, role_field) -> note` | `S`, `O`, `A`, `P`; `role_field` = `"role"`, `"gold_role"` or `None` |

**Shared format.** Every module reads and writes the same JSON object, one file per dialogue: a header (`dialogue_id`, `source`, `reference_note`) and a list of segments, each with `id`, `start`, `end`, `speaker`, `gold_role`, `role`, `role_prob` and `text`. Unknown values are `null`; fields are never removed. Roles are only `"Doctor"`, `"Patient"` or `null`. `gold_role` carries the dataset label where one exists, so the same file supports both evaluation and the demo. A checker, `common/format.py`, validates every file before it is committed (`python -m common.format file.json`).

**Working independently.** The format was agreed in the first week, together with a sample dialogue and mock versions of `assign_roles` and `generate_note` (`common/`). Each member developed and tested their module against the sample and the mocks, in their own folder, and the real modules replaced the mocks one import at a time. Nobody waited for another member's output, and integration took one change per module.

**Running the pipeline.** `app/pipeline.py` calls the three functions in order. For text it first converts `A: …` / `B: …` lines into the shared format; for audio it calls `transcribe`. The role module needs only a CPU; the note module runs the 4-bit model on a Colab T4 GPU (`transformers` backend) or locally through Ollama, and ASR runs on the same Colab GPU.

## 4 Speech Recognition and Diarization

**Setup.** The first module (`asr/transcribe.py`) turns an audio file into a transcript in the shared format. It uses WhisperX (Bain et al., 2023) with the Whisper `small` model and word-level alignment, and pyannote.audio (Bredin et al., 2020) with the `speaker-diarization-community-1` pipeline to decide who speaks when. Both are used as released; nothing is trained. The function returns segments with `start`, `end`, `speaker` (`SPEAKER_00`, `SPEAKER_01`, …) and `text`, and leaves `role`, `gold_role` and `role_prob` empty for the role module (Section 5). The speaker labels are arbitrary: which of the two is the doctor is not known at this stage, which is why roles must be inferred from the text.

**Data.** To evaluate on more varied speakers and consultations than we could record ourselves, we use PriMock57 (Papadopoulos Korfiatis et al., 2022), 57 role-played primary-care consultations in which the doctor and the patient were recorded on separate channels. For each consultation we mixed the two channels into one mono track, which is what a single microphone would give, and ran the pipeline on the first five minutes. The gold speaker of each utterance was derived from the two original channels: the role whose channel has the higher RMS energy during the utterance. Sound leaking from one channel into the other can make a few of these labels wrong, so the gold labels, and therefore the accuracies below, are approximate.

**Metric.** Speaker accuracy is the share of utterances whose diarized speaker matches the gold speaker, after each diarization label is mapped to the gold role that most of its utterances have (majority vote). Each consultation is scored separately and the counts are summed. Short means shorter than one second. We told the pipeline to expect two speakers (`num_speakers=2`).

**Results.** Table 4.1 gives the results. Overall, 1,923 of 2,050 utterances (93.8%) are attributed to the correct speaker. The errors are concentrated in short utterances: accuracy is 87.8% for utterances shorter than one second (674 utterances), such as "yes", "mm-hm" or interruptions, and 96.7% for longer ones (1,376 utterances). Replacing `small` with `medium` makes no meaningful difference: on the consultations where we compared them, the two models reach 96.0% and 96.5%. We therefore kept `small`, which is faster and fits the Colab T4 GPU used by the demo.

| Condition | Utterances | Speaker accuracy |
|---|---|---|
| All, `small` | 2,050 | 93.8% |
| Utterances < 1 s | 674 | 87.8% |
| Utterances ≥ 1 s | 1,376 | 96.7% |

*Table 4.1. Diarization accuracy on PriMock57 (first five minutes of each consultation, mixed to mono).*

**Word error rate.** On the same audio we compared the `small` transcripts with the human transcripts of PriMock57, after normalising case, punctuation and number spelling and removing fillers such as "um". The word error rate (substitutions, deletions and insertions over reference words) is 18.4% (3,130 errors over 17,004 words): 1,016 substitutions, 1,769 deletions and 345 insertions. However, 231 of the substitutions are only the spelling "ok" against "okay"; counting the two as the same word gives about 17%. Deletions are the largest error type. Words from both speakers are ordered by the start time of their transcript segment, so overlapping speech may raise the measured rate; we did not test this.

**Errors and limitations.** (i) Short utterances, such as back-channels and interruptions, are the main source of wrong speaker labels, as the table shows. (ii) In a few consultations the pipeline found three speakers instead of two, even though we asked for two. Their accuracy is below the average, but we did not test whether the extra speaker is the cause. (iii) In a control test on a 24-second dialogue in which one person (one of the authors) read both roles, diarization found a single speaker, which is correct for the audio; forcing two speakers split the recording at an arbitrary point in the middle of a sentence. Diarization follows voice, not role, so it needs two real speakers; the role module reports a warning when only one speaker is found. (iv) The transcript itself contains ASR errors on clinical words and short phrases (for example "stop" for "start"). (v) PriMock57 is clean, close-microphone speech, so accuracy on noisy phone recordings is expected to be lower.

## 5 Speaker-Role Classification

**Task and data.** Diarization returns arbitrary labels (`SPEAKER_00`, `SPEAKER_01`); this module decides which speaker is the doctor from what each one says. We use ACI-Bench (Yim et al., 2023), whose transcripts mark every turn with a `[doctor]` or `[patient]` tag; the tag is the training label and is removed from the input. We train on the 67 encounters of the training split (3,733 utterances), use the 20 validation encounters (1,012 utterances) as a development set, and report on a frozen test set, the 40 encounters (2,032 utterances) of `clinicalnlp_taskB_test1`. Splits are by encounter, so no conversation appears on both sides. Lines tagged `[patient_guest]` (38 in dev, 50 in test) are dropped, which leaves two encounters with doctor lines only: D2N076 in dev and D2N099 in test.

**Method.** All utterances of one speaker are joined into one document, which gives 134 training documents. Each document is represented by TF-IDF features over word 1–2-grams and character 3–5-grams (9,782 + 16,751 = 26,533 features) and classified by logistic regression with balanced class weights. Speaker names are never a feature. The highest-weighted words are easy to interpret: "your", "any", "have you" and "go ahead" point to the doctor; "my", "yes", "no" and "'ve been" to the patient. Some are specific to the dataset, such as "hey dragon", which doctors in ACI-Bench say to a dictation assistant; the out-of-domain test below checks that the model does not depend on them.

**Decision rule.** The model gives P(Doctor) for each speaker. With two speakers the two probabilities are normalised against each other, so exactly one becomes the Doctor. With three or more, which happens when diarization splits a voice, the speaker with the highest P(Doctor) is the Doctor and the others are Patients. With a single speaker a 0.5 threshold is used and the module warns that diarization did not separate the voices. It also warns when the dialogue has fewer than ten utterances.

**Baselines and BERT.** We compare with two rules: the first speaker is the doctor, and the speaker who says "you" more often is the doctor. As a neural alternative we fine-tuned `bert-base-uncased` (Devlin et al., 2019) on single utterances with fixed hyperparameters (2 epochs, learning rate 2e-5, batch size 16, maximum length 128) and three seeds; for a speaker-level decision its P(Doctor) is averaged over the speaker's utterances. A TF-IDF model trained on single utterances gives the matching comparison.

| System | Utterance acc., test | Speaker acc., dev | Speaker acc., test |
|---|---|---|---|
| **TF-IDF + LR, speaker text pooled (used)** | – | 95.0% | **97.5%** [92.5, 100] |
| TF-IDF + LR, per utterance | 86.8% [82.7, 90.4] | 95.0% | 97.5% [92.5, 100] |
| BERT, per utterance (mean of 3 seeds) | **88.1%** (87.7–88.5) | 90.0% † | 95.0% † |
| Rule: more "you" | – | 95.0% | 97.5% [92.5, 100] |
| Rule: first speaker | – | 100% | 95.0% [87.5, 100] |

*Table 5.1. Role classification on ACI-Bench (20 dev and 40 test encounters). Square brackets: 95% bootstrap CI over encounters (2,000 resamples, seed 0); round brackets: range over seeds. † The BERT script counts the two doctor-only encounters as errors. On the encounters with both speakers, BERT and our model are equal: 18 of 19 in dev and 38 of 39 in test.*

**Results.** Our model finds the doctor in 39 of 40 test encounters (Table 5.1). BERT is 1.3 points better on single utterances, but every seed lies inside the confidence interval of the TF-IDF model, and at the speaker level it is not better. Its lower score in Table 5.1 comes from D2N099, which has no patient lines, so the BERT script has nothing to compare and counts it as an error; on the 39 test encounters with both speakers, every BERT seed and our model find the doctor in 38. BERT brings no gain where the pipeline needs it, so we keep the TF-IDF model, which is 1.1 MiB and runs on a CPU. The "you" rule is as accurate as our model on this test set: full two-party consultations are an easy case, and 40 encounters cannot separate the better systems. Five-fold cross-validation on the training split, where each speaker is classified alone without the two-speaker constraint, gives 92.5% ± 4.9.

**Out of domain.** We applied the model, without retraining, to the 57 transcripts of PriMock57 (Papadopoulos Korfiatis et al., 2022), which are British primary-care consultations. It is correct on all 57, as is the "you" rule; the first-speaker rule falls to 70.2%. The amount of text is what matters (Table 5.2): with only the first four utterances accuracy is 70.2%, and it reaches 98.2% with ten. This is the reason for the ten-utterance warning.

| First utterances kept | 2 | 4 | 6 | 10 | 20 | all |
|---|---|---|---|---|---|---|
| Speaker accuracy | 45.8% | 70.2% | 91.2% | 98.2% | 100% | 100% |

*Table 5.2. Speaker accuracy on PriMock57 by dialogue length (57 consultations; 48 for two utterances, where both speakers must have spoken).*

**Effect of diarization errors.** We simulated diarization errors on the first five minutes of each PriMock57 transcript by giving utterances to the wrong speaker at the rates measured in Section 4 (12.2% below one second, 3.3% otherwise), and at two, four and six times these rates, with 20 random seeds each. The doctor is still identified in every consultation up to four times the measured rates, and in 99.6% at six times. Utterance-level role accuracy is 95.5%, 91.2%, 82.3% and 76.3%, equal to within 0.1 point to what a perfect role decision would give. After ASR, wrong roles therefore come almost entirely from diarization, not from the classifier. The simulation treats errors as independent, whereas real errors cluster around interruptions. On the one real ASR transcript in our repository (three minutes of one consultation) both speakers receive the right role and 56 of 64 segments (87.5%) end up with the correct one.

**Error analysis.** The per-utterance TF-IDF model makes 269 errors on the test set. An LLM (Claude) read a random sample of 30 of them in context and assigned each to a category: 17 are short back-channels ("okay", "bye") that carry no role information, 3 are patients addressing the doctor as "you", 5 are errors in the dataset's own tags, and 5 fit none of these: four are clear doctor lines that the model missed (three questions and a treatment recommendation) and one is a closing remark either speaker could make. BERT helps with patients' questions (18 → 8 errors) and patients' use of "you" (42 → 34) but not with back-channels (97 → 101). Pooling a speaker's utterances solves most of this, because a few informative sentences outweigh many uninformative ones.

The label errors also explain the speaker-level results. In D2N114, our only test error, the `[doctor]` and `[patient]` tags are swapped for nearly the whole conversation: the speaker tagged as patient says "i know you were sent here by your pcp". D2N082, our only development error, has the same problem. We did not change the frozen test set, so the reported accuracy stays 97.5%.

**Limitations.** The model is trained on English and is not usable on Turkish. It assumes one doctor per conversation and labels everyone else, including a relative or a nurse, as Patient. Very short dialogues are unreliable, and real ASR output was tested on one recording only.

## 6 SOAP Note Generation and the Role-Label Ablation

**Models and frozen prompt.** The note module (`notes/generate_note.py`) turns a transcript into a SOAP note with an open instruction-tuned LLM. The main model is Qwen2.5-7B-Instruct in 4-bit precision — the same model that produced the six exploratory notes. To check whether the result depends on the model, the whole ablation is repeated with Qwen3.5-9B (4-bit, text-only path, thinking disabled), the most recent Qwen generation that fits a 16 GB T4 GPU. Nothing is fine-tuned: the behaviour comes entirely from one prompt, `notes/istem_v1.txt`, which tells the model to use only information stated in the transcript, to record denied symptoms as denied, not to turn a doctor's question into a patient complaint, to place the patient's own reports in S and the clinician's findings in O, and to answer with JSON of four strings, `S`, `O`, `A`, `P`. The prompt is frozen (no copy in code, not edited after the first note) and decoding is greedy (temperature 0), so one input produces one note.

**Design of the ablation.** The experiment is an ablation on the input representation. Three conditions are compared on the same dialogues:

- **rollu (with roles):** every transcript line is prefixed with its speaker role, `Doctor:` or `Patient:`, taken from the gold ACI-Bench tags.
- **rolsuz (without roles):** the same utterances in the same order with no label — the model has to infer who is speaking from content alone.
- **predicted:** the prefixes come from our role classifier (Section 5) instead of the gold tags, so classifier decisions propagate into the note.

Model, prompt, decoding and the utterances themselves are identical; only the role prefix changes. The final set is the 40 frozen ACI-Bench test dialogues (`roles/predicted/test/`, 2,032 utterances): 40 dialogues × 3 conditions × 2 models = 240 notes. On 39 of the 40 dialogues the classifier's roles agree with the gold tags and the `predicted` notes are identical in text to `rollu`; only `D2N114`, whose ACI-Bench tags are swapped between the two speakers, differs, and there the classifier is the correct one. The classifier condition therefore also tests whether fixing a single mislabelled dialogue changes the conclusion (it does not).

**Evaluation.** Every note is scored against the ACI-Bench reference note — generated automatically and then reviewed and revised by domain experts (Yim et al., 2023) — with ROUGE-1, ROUGE-2 and ROUGE-L F-measure (stemmed). Structural measurements reused from the exploratory run are reported alongside: note length relative to the transcript, first-person sentences in S, and speech-recognition artefacts carried into the note. Because the 40 dialogues are paired, every condition comparison is a paired bootstrap over dialogues (2,000 resamples, seed 0; 95% percentile CI). Automatic numbers are supplemented by reading notes side by side with the transcript and the reference, and by flagging echo-like notes (note/transcript ratio ≥ 50%, ≥ 2 first-person S sentences or ≥ 3 ASR artefacts).

**Results.** Table 6.1 gives the means over the 40 test dialogues; Table 6.2 gives the paired differences with labels minus without labels.

| Model | Condition | R-1 | R-2 | R-L | chars | note/transcript | S first person | ASR |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B | rollu (gold) | 0.427 | 0.172 | 0.254 | 1,486 | 29% | 1.5/6.1 | 0.8 |
| Qwen2.5-7B | rolsuz (none) | 0.460 | 0.193 | 0.271 | 1,360 | 26% | 0.7/7.4 | 0.6 |
| Qwen2.5-7B | predicted | 0.427 | 0.171 | 0.254 | 1,488 | 29% | 1.5/6.1 | 0.8 |
| Qwen3.5-9B | rollu (gold) | 0.530 | 0.224 | 0.313 | 1,640 | 31% | 0.0/10.0 | 0.0 |
| Qwen3.5-9B | rolsuz (none) | 0.525 | 0.226 | 0.318 | 1,624 | 31% | 0.0/9.7 | 0.1 |
| Qwen3.5-9B | predicted | 0.528 | 0.224 | 0.313 | 1,632 | 31% | 0.0/10.0 | 0.0 |

*Table 6.1. Means over the 40 frozen test dialogues (n = 40 per row).*

| Metric | Qwen2.5-7B: rollu − rolsuz [95% CI] | Qwen3.5-9B: rollu − rolsuz [95% CI] |
|---|---|---|
| ROUGE-1 | **−0.033 [−0.053, −0.014]** | +0.005 [−0.007, +0.016] |
| ROUGE-2 | **−0.021 [−0.033, −0.010]** | −0.002 [−0.010, +0.006] |
| ROUGE-L | **−0.017 [−0.028, −0.005]** | −0.005 [−0.014, +0.004] |
| note/transcript ratio | +0.027 [−0.001, +0.058] | +0.001 [−0.011, +0.013] |
| first-person S sentences | +0.78 [−0.33, +1.95] | 0.00 |
| ASR artefacts | +0.30 [−0.28, +0.90] | −0.10 [−0.30, 0.00] |

*Table 6.2. Paired differences over the same 40 dialogues; bold CIs exclude 0.*

**Labels do not improve the note on the test set.** With Qwen2.5-7B, giving the labels lowers all three ROUGE scores; the ROUGE-1 difference is −0.033 with a CI that excludes zero, and `rolsuz` has the higher R-1 in 27 of the 40 dialogues. With Qwen3.5-9B the difference is +0.005 and the CI spans zero (the labelled condition is nominally ahead in 24 of 40 dialogues, but the mean gap is five thousandths); absolute scores are higher for the larger model (0.530 vs 0.427 R-1). No structural difference is significant for either model: the point estimates for Qwen2.5 move in the expected direction (longer notes, more first-person S sentences, more ASR artefacts with labels), but every CI includes zero, and Qwen3.5 shows no first-person or echo tendency in any condition. Echo flags occur in 8/40 labelled vs 6/40 unlabelled notes for Qwen2.5 (3 vs 1 with ratio ≥ 50%, 7 vs 6 with ≥ 2 first-person S sentences, 4 vs 5 with ≥ 3 ASR artefacts) and 1/40 in each condition for Qwen3.5. The predicted condition reproduces `rollu` (39 identical dialogues); on D2N114 fixing the swapped gold tags changes the note only slightly (Qwen2.5 R-1 0.425 → 0.433; Qwen3.5 0.548 → 0.476), so classifier error propagation is not what drives the result.

**What the reading adds.** The average hides two concrete failure modes that were visible in the exploratory notes as well. *Transcript echo:* on D2N120, Qwen2.5 with labels writes a 3,860-character note that is 79% of the transcript with 19 of 28 S sentences in the first person (`i've been better my primary care doctor wanted me to see you…`), while without labels it writes 2,473 characters (51%, 4 of 17 first-person S sentences). *Terse note style:* on several dialogues (D2N127, D2N111) `rollu` writes telegraphic items (`neck pain since February car crashes, pain level 12/10, …`) while `rolsuz` writes full sentences; because the ACI-Bench reference notes are prose, this style difference lowers ROUGE without necessarily losing content. *Shared number errors:* on D2N110 the transcript says "one ten over sixty five"; Qwen2.5 `rollu` writes 140/65 (wrong) while `rolsuz` writes 110/65 (right), and Qwen3.5 writes 106/65 (wrong) in both conditions. Errors of this kind — spelled-out numbers, like the exploratory `one eighteen over seventy two → 180/72` — persist with and without labels. Placeholder sections ("Not mentioned in the transcript.") are rare (2 notes with Qwen3.5, 1 with Qwen2.5) and no section is empty.

**Answer to the research question.** On the 40 frozen test dialogues, Doctor/Patient speaker labels do **not** improve the SOAP note: with Qwen2.5-7B they significantly lower ROUGE relative to no labels; with Qwen3.5-9B they make no measurable difference to ROUGE or to the structural measures. The effect is at best model-dependent in magnitude (negative vs null), and in neither model is it positive. The earlier three-dialogue impression — labels fixing negation scope on a short dialogue but causing a transcript echo on the longest — was exploratory and did not generalise to a mean gain; the echo phenomenon survives in individual dialogues, not as a shift of the mean. Practically, for prompt-only note generation with open models, speaker labels are not a free improvement, and a model that already writes clean third-person summaries (Qwen3.5-9B) is insensitive to them.

**Relation to recent work.** Brake and Schaaf (2024) compare a single model that writes the whole SOAP note with three section models and find that an architectural choice can change human-judged consistency while ROUGE differs by under 1%, and that an LLM judge agrees with humans on age and gender but not on body part or coherence. We vary the input instead of the output and find the mirror-image mismatch: the labels move ROUGE (for Qwen2.5) without a measured structural benefit, while the reading shows a style/echo effect that ROUGE registers only as lower overlap. Wang, H. et al. (2025) reach physician-acceptable notes with an open 13B model only after four adaptation stages (continued pre-training, supervised fine-tuning, RL from AI feedback and RLHF) and a clinician-fixed format; our frozen prompt is the no-adaptation end of that scale, so the weak, negative result is a lower bound for what role labels alone can do. NoteChat (Wang, J. et al., 2024) uses role-specific prompts on the generation side (physician and patient agents writing a dialogue from a note); our result shows that on the note-writing side the same role information, supplied as input labels, does not by itself improve the output.

**Limitations of this ablation.** Forty dialogues, one greedy generation per input per condition, one prompt and two models; no replicate seeds, so the CI reflects dialogue variation only. ROUGE rewards overlap with one prose reference note and is blind to attribution and negation scope; the manual reading is a targeted spot-check of the dialogues where the conditions differ most, not a complete annotated error count over 240 notes. Qwen3.5-9B is newer and larger, so its higher absolute scores are not a size-controlled model comparison; the comparison is included for robustness of the role-label effect.

## 7 Demo

The demo (`app/app.py`, Gradio) runs the whole pipeline in a browser. The user either pastes a conversation with speakers marked `A:` / `B:` or uploads or records English audio. The output shows:

- the transcript, coloured by predicted role (doctor blue, patient green), with each speaker's probability of being the doctor and, for audio, the time stamps;
- the SOAP note written with the predicted roles;
- optionally, the note written from the same transcript **without** speaker labels, side by side: the research question as a live comparison;
- the raw dialogue in the shared JSON format.

![Demo transcript with predicted roles](figures/demo_roles_warning.png){width=65%}

*Figure 2. Roles predicted for a four-utterance conversation (the interface is in Turkish: Doktor = Doctor, Hasta = Patient). The yellow box is the role module's warning that decisions on dialogues shorter than ten utterances are unreliable (Section 5).*

**Failure handling.** The interface reports which modules are live (real or mock) at the top. The role module's warnings (very short dialogue, only one speaker found by diarization) are shown above the transcript rather than hidden in a log. If the LLM cannot be reached, the demo shows a sample note and says so, instead of failing during a live presentation. The audio tab is disabled with an explanation when WhisperX is not installed.

**Running it.** `app/demo_colab.ipynb` sets everything up on a Colab T4 GPU: it installs the dependencies, optionally installs WhisperX with a Hugging Face token stored as a Colab secret, trains the role classifier (about ten seconds), warms up the LLM and prints a public `gradio.live` link. Without a GPU, `MEDSCRIBE_NOTES=mock python -m app.app` runs the same interface with the real role classifier and a mock note.

**Tests.** `app/test_app.py` (13 tests, no GPU needed) covers text parsing, the text and audio paths, the with/without-roles comparison, the warning display and the LLM fallback; the role module has its own tests (`roles/test_assign_roles.py`).

## 8 Discussion, Limitations and Conclusion

**Speaker roles are recoverable from text.** A bag-of-words classifier on each speaker's pooled text finds the doctor in 39 of 40 ACI-Bench test encounters, and the one disagreement has apparently swapped tags in the dataset. Pooling a speaker's utterances matters more than the model: single utterances are right 86.8% of the time, but averaging them per speaker gives 97.5%. On encounters where both speakers have lines, BERT and our model tie (38 of 39 on test), so we keep the smaller model. Accuracy depends on dialogue length, which is why the demo warns on short inputs.

**Labels do not raise ROUGE.** We expected the labels to help the LLM separate the patient's complaints from the doctor's questions. On the frozen test set, labels from our classifier lower all three ROUGE scores for Qwen2.5-7B, and for Qwen3.5-9B we find no measurable difference (Section 6). ROUGE cannot see who reported a symptom, and the planned attribution checklist and anonymous A/B condition were not run, so we cannot say whether labels reduce who-said-what errors.

**Errors are concentrated in a few notes.** With fixed rules we counted repeated sentences, broken contractions and fillers in the S section, and compared every blood pressure spoken in the 40 transcripts with the Qwen2.5-7B notes.

| Error (Qwen2.5-7B) | Predicted labels | No labels |
|---|---|---|
| Repeated sentence | 24 | 2 |
| Broken contraction | 13 | 2 |
| Filler | 7 | 9 |
| Wrong blood pressure | 3 | 1 |
| **Total** | **47** (9 notes) | **14** (6 notes) |

One note, D2N120, holds 19 of the 24 repeats, so this is not a general shift; the mean differences in first-person sentences and spoken-language residue have confidence intervals that include zero. The prompt never asks for a third-person summary, and testing that instruction is a natural next step. The predicted roles may still make a transcript easier to read and check, which is how the demo uses them; we did not test this with readers.

**Limitations.**

- Roles were scored on transcripts whose speakers were already separated; real ASR output was tested on one recording, and audio-to-note quality was not scored end to end.
- English only. No labelled Turkish clinical dialogue data exists, and collecting real patient data was not possible for ethical and legal (KVKK) reasons; the role model gives meaningless output on Turkish text.
- Small evaluation sets: 40 test encounters for both roles and notes, one greedy generation per note, one prompt and two models; the confidence intervals reflect only variation across dialogues.
- ASR was measured on clean, channel-merged mock consultations; real clinic recordings are noisier.
- ROUGE rewards word overlap with one reference note, not clinical correctness, and is blind to negation and to who reported a symptom; the manual reading is a targeted check of the dialogues where the conditions differ most, not a full error annotation.
- Generated notes can contain errors (numbers, added facts) and are drafts for a clinician to check, not a replacement for one.

**Ethics.** All data are public research datasets (ACI-Bench and PriMock57, both CC BY 4.0) or role-played; no real patient data were used.

**Conclusion.** MedScribe connects off-the-shelf ASR, a speaker-role classifier we trained, and a prompted open LLM into one working system, and uses it to ask whether knowing who said what helps an LLM write a clinical note. As measured by ROUGE the answer is no: with one frozen prompt and two open models, Doctor/Patient labels lower the score of the smaller model and make no measurable difference for the larger one. Speaker roles can be recovered from text with high accuracy; whether they reduce attribution errors in the note is the question to test next.

## Team Contributions

| Member | Module | Work |
|----------------|------------|------------------------------------------------------------------------|
| Alp Enes Şeker | 1 · ASR | WhisperX + pyannote `transcribe()`, PriMock57 audio preparation, diarization evaluation (small vs medium) |
| Yusuf Eren Nalbant | 2 · Roles | Role classifier and training, decision rules, frozen-test and BERT comparison, PriMock57 / ASR robustness tests, error review, predicted-role inputs for the note experiment |
| Ali Iskif | 3 · Notes | SOAP note module and frozen prompt, role-label ablation on the 40 test dialogues with two models (Qwen2.5-7B, Qwen3.5-9B), metrics and manual review; related work |
| Mehmet Akif Çavuş | 4 · Integration | Repository, shared JSON format, checker and mocks; Gradio demo (text and audio) and Colab notebook; frozen-test role evaluation baselines; presentation decks; report structure, build (PDF) and Sections 1–3, 7–8 |

Code: https://github.com/Pikseel/medscribe

## Use of AI Tools

As the course policy requires, we disclose the AI assistants used in this project. Every member reviewed, ran and edited what the tools produced, and is responsible for the submitted work.

| Member | Tools and use |
|----------------|------------------------------------------------------------------------------------|
| Alp Enes Şeker | Claude (Anthropic) helped me develop and debug the ASR and diarization pipeline and its evaluation, draft the text of Section 4 and build presentation slide 4. I ran the ASR and diarization experiments, reviewed and revised the text, and the reported numbers were checked against the repository's results files. |
| Yusuf Eren Nalbant | We used Claude (Anthropic) for planning and for dividing the tasks, and as support in writing code. For my part, this covered the role-classification code and its tests, the BERT, PriMock57 and diarization-noise experiments, the first pass of the 30-error review, and drafts of Section 5 and presentation slides 5–6. We went step by step, and at each step we checked what was being done and why before moving on. |
| Ali Iskif | Claude (Anthropic) helped implement and debug the note-generation module, the frozen prompt, the comparison/evaluation scripts and the Colab notebooks, and draft the report text. I ran the experiments with Qwen2.5-7B-Instruct and Qwen3.5-9B and re-ran the evaluation. |
| Mehmet Akif Çavuş | I used Claude as a coding and writing assistant for the demo and its tests, the build scripts, my presentation slides, and drafts of Sections 1–3 and 7–8. I also used Claude and GPT-6.3 Astra for a pre-submission review and for the error counts on slide 12. I directed this work and take responsibility for the content of my part. |

The LLMs inside the system (Qwen2.5-7B-Instruct and Qwen3.5-9B) are part of the method, not writing aids, and are described in Section 6.

## References


1. Kundan Krishna, Sopan Khosla, Jeffrey P. Bigham, and Zachary C. Lipton. 2021. “Generating SOAP Notes from Doctor-Patient Conversations Using Modular Summarization Techniques.” *Proceedings of ACL-IJCNLP 2021*, 4958–4972. https://doi.org/10.18653/v1/2021.acl-long.384
2. Wen-wai Yim, Yujuan Fu, Asma Ben Abacha, Neal Snider, Thomas Lin, and Meliha Yetisgen. 2023. “Aci-bench: a Novel Ambient Clinical Intelligence Dataset for Benchmarking Automatic Visit Note Generation.” *Scientific Data* 10, 586. https://doi.org/10.1038/s41597-023-02487-3
3. Asma Ben Abacha, Wen-wai Yim, Yadan Fan, and Thomas Lin. 2023. “An Empirical Study of Clinical Note Generation from Doctor-Patient Encounters.” *Proceedings of EACL 2023*, 2291–2302. https://doi.org/10.18653/v1/2023.eacl-main.168
4. Asma Ben Abacha, Wen-wai Yim, Griffin Adams, Neal Snider, and Meliha Yetisgen. 2023. “Overview of the MEDIQA-Chat 2023 Shared Tasks on the Summarization & Generation of Doctor-Patient Conversations.” *Proceedings of ClinicalNLP 2023*, 503–513. https://doi.org/10.18653/v1/2023.clinicalnlp-1.52
5. Alex Papadopoulos Korfiatis, Francesco Moramarco, Radmila Sarac, and Aleksandar Savkov. 2022. “PriMock57: A Dataset of Primary Care Mock Consultations.” *Proceedings of ACL 2022*, 588–598. https://doi.org/10.18653/v1/2022.acl-short.65
6. Alec Radford, Jong Wook Kim, Tao Xu, Greg Brockman, Christine McLeavey, and Ilya Sutskever. 2023. “Robust Speech Recognition via Large-Scale Weak Supervision.” *Proceedings of ICML 2023*, PMLR 202, 28492–28518. https://proceedings.mlr.press/v202/radford23a.html
7. Max Bain, Jaesung Huh, Tengda Han, and Andrew Zisserman. 2023. “WhisperX: Time-Accurate Speech Transcription of Long-Form Audio.” *Proceedings of Interspeech 2023*. https://doi.org/10.21437/Interspeech.2023-78
8. Hervé Bredin, Ruiqing Yin, Juan Manuel Coria, Gregory Gelly, Pavel Korshunov, Marvin Lavechin, Diego Fustes, Hadrien Titeux, Wassim Bouaziz, and Marie-Philippe Gill. 2020. “pyannote.audio: Neural Building Blocks for Speaker Diarization.” *Proceedings of ICASSP 2020*, 7124–7128. https://doi.org/10.1109/ICASSP40776.2020.9052974
9. Nathan Brake and Thomas Schaaf. 2024. “Comparing Two Model Designs for Clinical Note Generation; Is an LLM a Useful Evaluator of Consistency?” *Findings of the Association for Computational Linguistics: NAACL 2024*, 352–363. https://doi.org/10.18653/v1/2024.findings-naacl.25
10. Hanyin Wang, Chufan Gao, Bolun Liu, Qiping Xu, Guleid Hussein, Mohamad El Labban, Kingsley Iheasirim, Hariprasad Reddy Korsapati, Chuck Outcalt, and Jimeng Sun. 2025. “Towards Adapting Open-Source Large Language Models for Expert-Level Clinical Note Generation.” *Findings of the Association for Computational Linguistics: ACL 2025*, 12084–12117. https://doi.org/10.18653/v1/2025.findings-acl.626
11. Junda Wang, Zonghai Yao, Zhichao Yang, Huixue Zhou, Rumeng Li, Xun Wang, Yucheng Xu, and Hong Yu. 2024. “NoteChat: A Dataset of Synthetic Patient-Physician Conversations Conditioned on Clinical Notes.” *Findings of the Association for Computational Linguistics: ACL 2024*, 15183–15201. https://doi.org/10.18653/v1/2024.findings-acl.901
12. Jacob Devlin, Ming-Wei Chang, Kenton Lee, and Kristina Toutanova. 2019. “BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding.” *Proceedings of NAACL-HLT 2019*, 4171–4186. https://doi.org/10.18653/v1/N19-1423
13. Qwen Team. 2024. “Qwen2.5 Technical Report.” arXiv:2412.15115. https://doi.org/10.48550/arXiv.2412.15115
14. Qwen Team. 2026. “Qwen3.5-9B.” Model card, Hugging Face. https://huggingface.co/Qwen/Qwen3.5-9B
15. Chin-Yew Lin. 2004. “ROUGE: A Package for Automatic Evaluation of Summaries.” *Text Summarization Branches Out*, 74–81. https://aclanthology.org/W04-1013/

### Dataset licences

- ACI-Bench: CC BY 4.0, as distributed with the dataset: https://github.com/wyim/aci-bench
- PriMock57: CC BY 4.0, verified from the official licence file: https://github.com/babylonhealth/primock57/blob/main/LICENSE.md
