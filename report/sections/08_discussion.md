<!-- owner: Kişi 4 (Akif) -->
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
