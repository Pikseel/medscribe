<!-- owner: Kişi 1 (Alp Enes Şeker). Replace the guidance below with your text; keep the heading. -->
## 4 Speech Recognition and Diarization

> **TODO (Kişi 1):** write this section (about 0.5–1 page). Suggested content, all already in the repo:
> - Setup: WhisperX `small` + alignment + pyannote `speaker-diarization-community-1`; why PriMock57 instead of our own recording; how the mono recording and the gold speaker labels were made from the two channels (`asr/README.md`).
> - Results table: speaker accuracy 93.8% (1923 / 2050 utterances, 20 consultations, first 5 minutes); short (< 1 s) 87.8% vs long 96.7%; small vs medium (`results/kisi1_eval_small.csv`, `results/kisi1_eval_medium.csv`).
> - Observed errors and limitations: short back-channels, overlaps, clinical-term ASR errors, the single-speaker failure when one person reads both roles.
