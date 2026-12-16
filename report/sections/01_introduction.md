<!-- owner: Kişi 4 (Akif) -->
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
