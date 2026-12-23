<!-- owner: Kişi 4 (Akif) -->
# MedScribe: Speaker-Role Detection and SOAP Note Generation from Doctor–Patient Conversations

**Team 17** — Alp Enes Şeker, Yusuf Eren Nalbant, Ali Iskif, Mehmet Akif Çavuş · CSE 484 Natural Language Processing with Deep Learning, Gebze Technical University, Fall 2026

## Abstract

Speech recognition with diarization separates speakers but does not say which one is the doctor. We ask whether Doctor/Patient speaker labels improve the SOAP note an open LLM writes from a transcript. MedScribe transcribes audio with WhisperX and pyannote, labels speakers with a TF-IDF + logistic-regression classifier trained on ACI-Bench, and prompts Qwen2.5-7B or Qwen3.5-9B with a frozen prompt. The classifier finds the doctor in 39 of 40 frozen test encounters (97.5%). On the same 40 dialogues, labels from the classifier change ROUGE-1 by −0.033 (95% CI −0.053 to −0.014) with Qwen2.5-7B and by +0.003 (−0.009 to +0.014) with Qwen3.5-9B. A repeated Qwen2.5-7B run gave a similar result. For prompt-only note generation with these models, speaker labels do not improve the note as measured by ROUGE; whether they reduce who-said-what errors remains untested.
