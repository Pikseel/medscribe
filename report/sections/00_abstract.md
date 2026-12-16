<!-- owner: Kişi 4 (Akif). The two TODO lines are filled after Kişi 3's final experiment. -->
# MedScribe: Speaker-Role Detection and SOAP Note Generation from Doctor–Patient Conversations

**Team 17** — Alp Enes Şeker, Yusuf Eren Nalbant, Ali, Mehmet Akif Çavuş · CSE 484 Natural Language Processing with Deep Learning, Gebze Technical University, Fall 2026

## Abstract

Clinicians spend a large share of their time writing visit notes. Automatic speech recognition (ASR) with speaker diarization can turn a consultation into a transcript, but diarization only says *Speaker 0* and *Speaker 1*; it does not say which speaker is the doctor. We build MedScribe, a working pipeline that (1) transcribes and diarizes the audio with WhisperX and pyannote, (2) labels each speaker as Doctor or Patient with a classifier we train on ACI-Bench, and (3) asks an open instruction-tuned LLM (Qwen2.5-7B-Instruct, 4-bit) to write a SOAP note from the transcript. Our research question is whether Doctor/Patient speaker labels improve the note the LLM writes. A TF-IDF + logistic-regression speaker classifier identifies the doctor in 39 of 40 held-out ACI-Bench encounters (97.5%), outperforming a fine-tuned BERT at the speaker level (95%) even though BERT is slightly better per utterance (88.1% vs 86.8%); the only remaining speaker-level error is a mislabelled encounter in the dataset itself. On real ASR output from PriMock57 consultations, diarization assigns 93.8% of utterances to the correct speaker.

> **TODO (Kişi 4, after Kişi 3):** one sentence with the final with-roles vs without-roles result on the frozen test dialogues (ROUGE / BERTScore and the manual reading).

All components are combined in a Gradio demo that accepts text or audio and can show the notes written with and without roles side by side.
