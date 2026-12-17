<!-- owner: Kişi 3 (Ali) — CSE 654 individual research section. -->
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
