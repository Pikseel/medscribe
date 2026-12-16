<!-- owner: Kişi 4 (Akif). The TODO lines depend on Sections 4–6. -->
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
