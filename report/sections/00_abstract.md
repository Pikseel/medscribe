<!-- owner: Kişi 4 (Akif) -->
# MedScribe: Speaker-Role Detection and SOAP Note Generation from Doctor–Patient Conversations

**Team 17** — Alp Enes Şeker, Yusuf Eren Nalbant, Ali Iskif, Mehmet Akif Çavuş · CSE 484 Natural Language Processing with Deep Learning, Gebze Technical University, Fall 2026

## Abstract

Clinicians spend a large share of their time writing visit notes. Automatic speech recognition (ASR) with speaker diarization can turn a consultation into a transcript, but diarization only says *Speaker 0* and *Speaker 1*; it does not say which speaker is the doctor. We build MedScribe, a working pipeline that (1) transcribes and diarizes the audio with WhisperX and pyannote, (2) labels each speaker as Doctor or Patient with a classifier we train on ACI-Bench, and (3) asks an open instruction-tuned LLM (Qwen2.5-7B-Instruct, 4-bit; Qwen3.5-9B as a second model) to write a SOAP note from the transcript with a frozen prompt. Our research question is whether Doctor/Patient speaker labels improve the note the LLM writes. A TF-IDF + logistic-regression speaker classifier identifies the doctor in 39 of 40 held-out ACI-Bench encounters (97.5%), outperforming a fine-tuned BERT at the speaker level (95%) even though BERT is slightly better per utterance (88.1% vs 86.8%); the only remaining speaker-level error is a mislabelled encounter in the dataset itself. On real ASR output from PriMock57 consultations, diarization assigns 93.8% of utterances to the correct speaker.

The answer to the research question is negative. On the same 40 held-out encounters, run with gold labels, predicted labels and no labels, the labels do not improve the note: with Qwen2.5-7B they lower ROUGE-1 from 0.460 to 0.427 (paired difference −0.033, 95% bootstrap CI [−0.053, −0.014]), and with Qwen3.5-9B they make no measurable difference (+0.005, CI [−0.007, +0.016]). Notes written from predicted roles are almost identical to those written from gold roles, so classifier errors do not explain the result; reading the notes shows that labelled transcripts sometimes make the smaller model echo the dialogue in the first person instead of summarising it.

All components are combined in a Gradio demo that accepts text or audio and can show the notes written with and without roles side by side.
