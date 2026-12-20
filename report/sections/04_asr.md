<!-- owner: Kişi 1 (Alp Enes Şeker) -->
## 4 Speech Recognition and Diarization

**Setup.** The first module (`asr/transcribe.py`) turns an audio file into a transcript in the shared format. It uses WhisperX (Bain et al., 2023) with the Whisper `small` model and word-level alignment, and pyannote.audio (Bredin et al., 2020) with the `speaker-diarization-community-1` pipeline to decide who speaks when. Both are used as released; nothing is trained. The function returns segments with `start`, `end`, `speaker` (`SPEAKER_00`, `SPEAKER_01`, …) and `text`, and leaves `role`, `gold_role` and `role_prob` empty for the role module (Section 5). The speaker labels are arbitrary: which of the two is the doctor is not known at this stage, which is why roles must be inferred from the text.

**Data.** To evaluate on more varied speakers and consultations than we could record ourselves, we use PriMock57 (Papadopoulos Korfiatis et al., 2022), 57 role-played primary-care consultations in which the doctor and the patient were recorded on separate channels. For each consultation we mixed the two channels into one mono track, which is what a single microphone would give, and ran the pipeline on the first five minutes. The gold speaker of each utterance was derived from the two original channels: the role whose channel has the higher RMS energy during the utterance. Sound leaking from one channel into the other can make a few of these labels wrong, so the gold labels, and therefore the accuracies below, are approximate.

**Metric.** Speaker accuracy is the share of utterances whose diarized speaker matches the gold speaker, after each diarization label is mapped to the gold role that most of its utterances have (majority vote). Each consultation is scored separately and the counts are summed. Short means shorter than one second. We told the pipeline to expect two speakers (`num_speakers=2`).

**Results.** Table 4.1 gives the results. Overall, 1,923 of 2,050 utterances (93.8%) are attributed to the correct speaker. The errors are concentrated in short utterances: accuracy is 87.8% for utterances shorter than one second (674 utterances), such as "yes", "mm-hm" or interruptions, and 96.7% for longer ones (1,376 utterances). Replacing `small` with `medium` makes no meaningful difference: on the consultations where we compared them, the two models reach 96.0% and 96.5%. We therefore kept `small`, which is faster and fits the Colab T4 GPU used by the demo.

| Condition | Utterances | Speaker accuracy |
|---|---|---|
| All, `small` | 2,050 | 93.8% |
| Utterances < 1 s | 674 | 87.8% |
| Utterances ≥ 1 s | 1,376 | 96.7% |

*Table 4.1. Diarization accuracy on PriMock57 (first five minutes of each consultation, mixed to mono).*

**Errors and limitations.** (i) Short utterances, such as back-channels and interruptions, are the main source of wrong speaker labels, as the table shows. (ii) In a few consultations the pipeline found three speakers instead of two, even though we asked for two. Their accuracy is below the average, but we did not test whether the extra speaker is the cause. (iii) In a control test on a 24-second dialogue in which one person (one of the authors) read both roles, diarization found a single speaker, which is correct for the audio; forcing two speakers split the recording at an arbitrary point in the middle of a sentence. Diarization follows voice, not role, so it needs two real speakers; the role module reports a warning when only one speaker is found. (iv) The transcript itself contains ASR errors on clinical words and short phrases (for example "start" for "stop"); we did not measure word error rate, only speaker accuracy. (v) PriMock57 is clean, close-microphone speech, so accuracy on noisy phone recordings is expected to be lower.
