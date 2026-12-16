<!-- owner: Kişi 2 (Yusuf Eren Nalbant). Replace the guidance below with your text; keep the heading. -->
## 5 Speaker-Role Classification

> **TODO (Kişi 2):** write this section (about 1–1.5 pages; this is the main NLP contribution). Suggested content, all already in the repo (`roles/README.md`, `results/kisi2_*`):
> - Data: ACI-Bench train 67 / dev 20 / frozen test 40 encounters; how utterances were labelled.
> - Method: TF-IDF + logistic regression on each speaker's concatenated text; decision rule for 1, 2 and 3+ speakers; the short-dialogue warning.
> - Results: speaker accuracy 0.95 dev / 0.975 test; utterance-level TF-IDF 0.868 vs BERT 0.881 (3 seeds), BERT speaker-level 0.95; why TF-IDF stays the production model.
> - Out of domain: PriMock57 (57 consultations), first-N-utterance curve (4 → 70%, 10 → 98%), simulated diarization noise, real ASR output.
> - Error analysis: the 30-error review (`results/kisi2_error_review.md`), including the two encounters whose ACI-Bench tags are swapped.
