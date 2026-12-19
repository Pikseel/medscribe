<!-- owner: Kişi 4 (Akif) -->
## 8 Discussion, Limitations and Conclusion

**Speaker roles are recoverable from text.** A bag-of-words classifier on each speaker's pooled text identifies the doctor almost perfectly within ACI-Bench, and the only remaining error is a dataset labelling error. Pooling a speaker's utterances matters more than the model: BERT is better per utterance but not per speaker. Accuracy depends on dialogue length, which is why the demo warns on short inputs.

**Knowing who spoke does not help the note writer.** We expected the labels to help the LLM separate the patient's complaints from the doctor's questions. On the frozen test set they did not: with Qwen2.5-7B the labelled notes score lower on all three ROUGE measures, and with Qwen3.5-9B there is no difference (Section 6). The labels change *how* the smaller model writes more than *what* it knows. With `Doctor:` / `Patient:` prefixes the input looks like a dialogue to be continued, and on some transcripts the model copies utterances in the first person (on D2N120 the labelled note is 79% as long as the transcript) or switches to terse lists that share fewer words with the prose reference. The larger model writes clean third-person summaries in every condition and is insensitive to the labels. Errors that matter clinically, such as spelled-out blood pressures turned into wrong numbers, appear with and without labels. Two practical conclusions follow. First, the prompt, not the input format, is where the gain would come from: the frozen prompt never asks for a third-person summary, and adding that instruction is the obvious next step. Second, the role classifier is still useful, but for the reader rather than the model: it turns `SPEAKER_00` / `SPEAKER_01` into a transcript a clinician can check, which is how the demo uses it.

**Limitations.**

- English only. No labelled Turkish clinical dialogue data exists, and collecting real patient data was not possible for ethical and legal (KVKK) reasons; the role model gives meaningless output on Turkish text.
- Small evaluation sets: 40 test encounters for both roles and notes, one greedy generation per note, one prompt and two models; the confidence intervals reflect only variation across dialogues.
- ASR was measured on clean, channel-merged mock consultations; real clinic recordings are noisier.
- ROUGE rewards word overlap with one reference note, not clinical correctness, and is blind to negation and to who reported a symptom; the manual reading is a targeted check of the dialogues where the conditions differ most, not a full error annotation.
- Generated notes can contain errors (numbers, added facts) and are drafts for a clinician to check, not a replacement for one.

**Ethics.** All data are public research datasets (ACI-Bench and PriMock57, both CC BY 4.0) or role-played; no real patient data were used.

**Conclusion.** MedScribe connects off-the-shelf ASR, a speaker-role classifier we trained, and a prompted open LLM into one working system, and uses it to ask whether knowing who said what helps an LLM write a clinical note. The answer to that question is no: for prompt-only note generation with open models, Doctor/Patient labels are not a free improvement, and with a smaller model they can make the note worse. Speaker roles can be recovered from text with high accuracy, but their value lies in making the transcript readable and checkable, not in the note the model writes.
