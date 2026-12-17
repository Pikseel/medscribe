# MedScribe: Speaker-Role Detection and SOAP Note Generation from Doctor–Patient Conversations

**Team 17** — Alp Enes Şeker, Yusuf Eren Nalbant, Ali, Mehmet Akif Çavuş · CSE 484 Natural Language Processing with Deep Learning, Gebze Technical University, Fall 2026

## Abstract

Clinicians spend a large share of their time writing visit notes. Automatic speech recognition (ASR) with speaker diarization can turn a consultation into a transcript, but diarization only says *Speaker 0* and *Speaker 1*; it does not say which speaker is the doctor. We build MedScribe, a working pipeline that (1) transcribes and diarizes the audio with WhisperX and pyannote, (2) labels each speaker as Doctor or Patient with a classifier we train on ACI-Bench, and (3) asks an open instruction-tuned LLM (Qwen2.5-7B-Instruct, 4-bit) to write a SOAP note from the transcript. Our research question is whether Doctor/Patient speaker labels improve the note the LLM writes. A TF-IDF + logistic-regression speaker classifier identifies the doctor in 39 of 40 held-out ACI-Bench encounters (97.5%), outperforming a fine-tuned BERT at the speaker level (95%) even though BERT is slightly better per utterance (88.1% vs 86.8%); the only remaining speaker-level error is a mislabelled encounter in the dataset itself. On real ASR output from PriMock57 consultations, diarization assigns 93.8% of utterances to the correct speaker.

> **TODO (Kişi 4, after Kişi 3):** one sentence with the final with-roles vs without-roles result on the frozen test dialogues (ROUGE / BERTScore and the manual reading).

All components are combined in a Gradio demo that accepts text or audio and can show the notes written with and without roles side by side.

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

```
audio ──► 1 ASR + diarization ──► 2 speaker roles ──► 3 SOAP note ──► 4 demo
          asr/transcribe.py       roles/assign_roles.py  notes/generate_note.py  app/app.py
          (WhisperX, pyannote)    (TF-IDF + LR, ours)    (Qwen2.5-7B, frozen prompt)  (Gradio)
text  ─────────────────────────────┘
```
*Figure 1. Pipeline. Text input enters at step 2 with speakers written as `A:` / `B:`.*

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

> **TODO (Kişi 1):** write this section (about 0.5–1 page). Suggested content, all already in the repo:
> - Setup: WhisperX `small` + alignment + pyannote `speaker-diarization-community-1`; why PriMock57 instead of our own recording; how the mono recording and the gold speaker labels were made from the two channels (`asr/README.md`).
> - Results table: speaker accuracy 93.8% (1923 / 2050 utterances, 20 consultations, first 5 minutes); short (< 1 s) 87.8% vs long 96.7%; small vs medium (`results/kisi1_eval_small.csv`, `results/kisi1_eval_medium.csv`).
> - Observed errors and limitations: short back-channels, overlaps, clinical-term ASR errors, the single-speaker failure when one person reads both roles.

## 5 Speaker-Role Classification

> **TODO (Kişi 2):** write this section (about 1–1.5 pages; this is the main NLP contribution). Suggested content, all already in the repo (`roles/README.md`, `results/kisi2_*`):
> - Data: ACI-Bench train 67 / dev 20 / frozen test 40 encounters; how utterances were labelled.
> - Method: TF-IDF + logistic regression on each speaker's concatenated text; decision rule for 1, 2 and 3+ speakers; the short-dialogue warning.
> - Results: speaker accuracy 0.95 dev / 0.975 test; utterance-level TF-IDF 0.868 vs BERT 0.881 (3 seeds), BERT speaker-level 0.95; why TF-IDF stays the production model.
> - Out of domain: PriMock57 (57 consultations), first-N-utterance curve (4 → 70%, 10 → 98%), simulated diarization noise, real ASR output.
> - Error analysis: the 30-error review (`results/kisi2_error_review.md`), including the two encounters whose ACI-Bench tags are swapped.

## 6 SOAP Note Generation and the Role-Label Ablation

**Model and frozen prompt.** The note module (`notes/generate_note.py`) turns a transcript into a SOAP note with an open instruction-tuned LLM, Qwen2.5-7B-Instruct in 4-bit precision. Nothing is fine-tuned: the behaviour comes entirely from one prompt, `notes/istem_v1.txt`, which tells the model to use only information stated in the transcript, to record denied symptoms as denied, not to turn a doctor's question into a patient complaint, to place the patient's own reports in S and the clinician's findings in O, and to answer with JSON of four strings, `S`, `O`, `A`, `P`. The prompt is frozen: there is no copy of it in the code, and it was not edited after the first note was generated. Decoding is greedy (temperature 0), so one input produces one note.

**Design of the ablation.** The experiment is an ablation on the input representation. Two conditions are compared:

- **rollu (with roles):** every transcript line is prefixed with its speaker role, `Doctor:` or `Patient:`, taken from the gold ACI-Bench tags.
- **rolsuz (without roles):** the same utterances in the same order with no label — the model has to infer who is speaking from content alone.

Model, prompt, decoding and the utterances themselves are identical; only the role prefix changes. A second model (Qwen3.5-9B, the latest Qwen generation that fits a T4 in 4-bit) repeats the three conditions to test whether the direction is model-specific. Gold roles measure the effect of the labels at their best. The final test set also allows a third condition, **predicted**, in which the prefixes come from our role classifier (Section 5) rather than from the gold tags, so that classifier errors can propagate into the note; an anonymous `A:` / `B:` condition would separate knowing the turns from knowing the roles. The exploratory run reported here covers three ACI-Bench training dialogues — `D2N050` (kidney stones), `D2N053` (itchy scalp) and `D2N060` (left foot pain), 25–26 utterances each and all containing negation.

**Evaluation.** Every note is scored against the clinician-written reference note with ROUGE-1, ROUGE-2 and ROUGE-L F-measure (stemmed), and measured structurally: note length relative to the transcript, first-person sentences in S, and speech-recognition artefacts carried into the note. These numbers are supplemented by reading all six notes side by side with the transcript and the reference (`notes/findings.md`). The reading is essential: ROUGE counts shared n-grams, so it barely moves when a negation flips, when a complaint is moved from S to O, or when the model copies a sentence instead of summarising it.

**Results.** ROUGE is flat: on three dialogues the mean R-1 is 0.479 with labels and 0.481 without, R-L 0.316 and 0.317, R-2 0.217 and 0.212.

| Dialogue | rollu R-1 | rolsuz R-1 | rollu R-L | rolsuz R-L |
|---|---|---|---|---|
| `aci_001` | 0.503 | 0.516 | 0.310 | 0.327 |
| `aci_002` | 0.418 | 0.467 | 0.330 | 0.329 |
| `aci_003` | 0.516 | 0.460 | 0.308 | 0.295 |
| **Mean** | **0.479** | **0.481** | **0.316** | **0.317** |

The structural measurements and the reading show that labels changed *what* the model wrote even though they did not change how much it overlapped the reference:

| Dialogue | rollu chars | rolsuz chars | rollu / rolsuz of transcript | first-person S (rollu / rolsuz) | ASR artefacts (rollu / rolsuz) |
|---|---|---|---|---|---|
| `aci_001` | 1,178 | 1,173 | 29% / 29% | 0/6 / 0/6 | 1 / 0 |
| `aci_002` | 627 | 797 | 13% / 17% | 0/3 / 0/4 | 0 / 0 |
| `aci_003` | 3,229 | 1,329 | 65% / 27% | 7/9 / 0/4 | 7 / 0 |

Three findings follow.

*The labels fixed a negation-scope error on a short dialogue.* On `aci_002` the labelled note writes “no joint pain, no fever, no weight loss”, repeating “no” before each item; without labels the note writes “no joint pain, fever, weight loss”, so fever and weight loss read as present. The plan predicted exactly this failure — negation in a doctor's question — and it occurred only in the unlabelled condition.

*On the longest dialogue the labels caused a transcript echo.* `aci_003` has the longest transcript (4,998 characters). With `Doctor:` / `Patient:` prefixes the model wrote 3,229 characters, 65% of the transcript, opened S with “i’m doing alright aside from this foot pain that i have”, kept speech-recognition artefacts such as “gon na” and “do n’t”, and placed 7 of 9 S sentences in the first person; the Assessment section copied the doctor's explanation almost verbatim. Without labels the same model wrote a 1,329-character third-person summary. The prefixes appear to turn the input into a dialogue to continue rather than a transcript to summarise.

*Some errors are common to both conditions.* In `aci_001` both notes turn the spoken “one eighteen over seventy two” into 180/72, and both add “push fluids” although neither the transcript nor the reference mentions it. In `aci_003` both notes carry “right foot” from the patient's wording although the doctor, the examination, the X-ray and the reference note say left foot; this is an ambiguity in the source transcript, not a role error.

**Answer to the research question.** Doctor/Patient speaker labels are not uniformly better. In this exploratory ablation they improved scope on a short negation-heavy dialogue but made the model echo the longest transcript; the effect is conditional on the conversation, and the average ROUGE difference (0.002) is far below what the per-dialogue changes would matter for. The practical fix is visible in the failure: the prompt never says “summarise in the third person; do not copy utterances”, so the role prefixes are an invitation to continue the dialogue. With three dialogues, one deterministic run per condition and no confidence interval, the finding is directional, not significant.

**Relation to recent work.** Brake and Schaaf (2024) compare a single model that writes the whole SOAP note with three section models and find the same gap between metrics and clinical judgement: the ROUGE difference is under 1%, while human reviewers prefer the whole-note model on consistency, and an LLM judge agrees with humans on age and gender but not on body part or coherence. Our ROUGE-flat / errors-moved pattern is the input-side version of that result. Wang, H. et al. (2025) show that reaching physician-acceptable notes with an open 13B model takes four adaptation stages — continued pre-training, supervised fine-tuning, reinforcement learning from AI feedback and RLHF — and a reference format fixed by clinicians; our frozen prompt is the no-adaptation end of that scale. NoteChat (Wang, J. et al., 2024) uses role-specific prompts on the generation side, where physician and patient agents write dialogue from a note; we vary whether the roles are visible to the model doing the opposite transformation.

> **TODO (Kişi 3):** add the frozen-test table (40 dialogues × 3 conditions × 2 models: Qwen2.5-7B-Instruct and Qwen3.5-9B; ROUGE, paired bootstrap, model comparison) and confirm the direction before the final submission. Runner: `notes/colab_final.ipynb`; metrics: `python -m notes.eval_final --notes-dir notes/final_outputs notes/final_outputs_qwen35` → `results/kisi3_final_notes.md`.

## 7 Demo

The demo (`app/app.py`, Gradio) runs the whole pipeline in a browser. The user either pastes a conversation with speakers marked `A:` / `B:` or uploads or records English audio. The output shows:

- the transcript, coloured by predicted role (doctor blue, patient green), with each speaker's probability of being the doctor and, for audio, the time stamps;
- the SOAP note written with the predicted roles;
- optionally, the note written from the same transcript **without** speaker labels, side by side: the research question as a live comparison;
- the raw dialogue in the shared JSON format.

![Demo transcript with predicted roles](figures/demo_roles_warning.png)
*Figure 2. Roles predicted for a four-utterance conversation. The yellow box is the role module's warning that decisions on dialogues shorter than ten utterances are unreliable (Section 5).*

**Failure handling.** The interface reports which modules are live (real or mock) at the top. The role module's warnings (very short dialogue, only one speaker found by diarization) are shown above the transcript rather than hidden in a log. If the LLM cannot be reached, the demo shows a sample note and says so, instead of failing during a live presentation. The audio tab is disabled with an explanation when WhisperX is not installed.

**Running it.** `app/demo_colab.ipynb` sets everything up on a Colab T4 GPU: it installs the dependencies, optionally installs WhisperX with a Hugging Face token stored as a Colab secret, trains the role classifier (about ten seconds), warms up the LLM and prints a public `gradio.live` link. Without a GPU, `MEDSCRIBE_NOTES=mock python -m app.app` runs the same interface with the real role classifier and a mock note.

**Tests.** `app/test_app.py` (13 tests, no GPU needed) covers text parsing, the text and audio paths, the with/without-roles comparison, the warning display and the LLM fallback; the role module has its own tests (`roles/test_assign_roles.py`).

> **TODO (Kişi 4):** add one screenshot of the Colab run with a real LLM note (both notes side by side).

## 8 Discussion, Limitations and Conclusion

**Speaker roles are recoverable from text.** A bag-of-words classifier on each speaker's pooled text identifies the doctor almost perfectly within ACI-Bench, and the only remaining error is a dataset labelling error. Pooling a speaker's utterances matters more than the model: BERT is better per utterance but not per speaker. Accuracy depends on dialogue length, which is why the demo warns on short inputs.

> **TODO (Kişi 4, after Kişi 3):** two or three sentences on what the note experiment shows (do roles help, hurt, or both; which failure modes).

**Limitations.**
- English only. No labelled Turkish clinical dialogue data exists, and collecting real patient data was not possible for ethical and legal (KVKK) reasons; the role model gives meaningless output on Turkish text.
- Small evaluation sets: 40 test encounters for roles and a limited number of dialogues for notes; confidence intervals are wide.
- ASR was measured on clean, channel-merged mock consultations; real clinic recordings are noisier.
- Automatic note metrics (ROUGE, BERTScore) reward overlap with one reference note, not clinical correctness; the manual reading is essential.
- Generated notes can contain errors (numbers, added facts) and are drafts for a clinician to check, not a replacement for one.

**Ethics.** All data are public research datasets (ACI-Bench and PriMock57, both CC BY 4.0) or role-played; no real patient data were used.

**Conclusion.** MedScribe connects off-the-shelf ASR, a speaker-role classifier we trained, and a prompted open LLM into one working system, and uses it to ask whether knowing who said what helps an LLM write a clinical note.

> **TODO (Kişi 4, after Kişi 3):** final sentence answering the research question.

## Team Contributions

| Member | Module | Work |
|---|---|---|
| Alp Enes Şeker | 1 · ASR | WhisperX + pyannote `transcribe()`, PriMock57 audio preparation, diarization evaluation (small vs medium) |
| Yusuf Eren Nalbant | 2 · Roles | Role classifier and training, decision rules, frozen-test and BERT comparison, PriMock57 / ASR robustness tests, error review, predicted-role inputs for the note experiment |
| Ali | 3 · Notes | SOAP note module and frozen prompt, with/without-roles experiment, comparison metrics and manual review |
| Mehmet Akif Çavuş | 4 · Integration | Repository, shared JSON format, checker and mocks; Gradio demo (text and audio) and Colab notebook; frozen-test role evaluation baselines; presentation decks; report structure and Sections 1–3, 7–8 |

Code: https://github.com/Pikseel/medscribe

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
10. Hanyin Wang, Chufan Gao, Bolun Liu, Qiping Xu, Guleid Hussein, Mohamad El Labban, Kingsley Iheasirim, Hariprasad Korsapati, Chuck Outcalt, and Jimeng Sun. 2025. “Towards Adapting Open-Source Large Language Models for Expert-Level Clinical Note Generation.” *Findings of the Association for Computational Linguistics: ACL 2025*, 12084–12117. https://doi.org/10.18653/v1/2025.findings-acl.626
11. Junda Wang, Zonghai Yao, Zhichao Yang, Huixue Zhou, Rumeng Li, Xun Wang, Yucheng Xu, and Hong Yu. 2024. “NoteChat: A Dataset of Synthetic Patient-Physician Conversations Conditioned on Clinical Notes.” *Findings of the Association for Computational Linguistics: ACL 2024*, 15183–15201. https://doi.org/10.18653/v1/2024.findings-acl.901

### Dataset licences

- ACI-Bench: CC BY 4.0, as distributed with the dataset: https://github.com/wyim/aci-bench
- PriMock57: CC BY 4.0, verified from the official licence file: https://github.com/babylonhealth/primock57/blob/main/LICENSE.md
