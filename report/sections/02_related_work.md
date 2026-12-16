<!-- owner: Kişi 4 (Akif) -->
## 2 Related Work

**Note generation from conversations.** Krishna et al. (2021) generate SOAP notes from doctor–patient conversations with a modular approach: they first extract the utterances relevant to each section and then summarise them, showing that structure in the input helps. Ben Abacha et al. (2023a) compare a range of models for clinical note generation from encounters, and the MEDIQA-Chat 2023 shared tasks (Ben Abacha et al., 2023b) benchmarked many systems on the same problem. Our note module differs in that it trains nothing: it uses a frozen prompt with an open 7B instruction-tuned model, which lets us isolate one input variable, the speaker labels.

**Datasets.** ACI-Bench (Yim et al., 2023) provides full visit transcripts with `[doctor]` / `[patient]` tags and reference notes; we use it to train and test the role classifier and as input to the note experiment. PriMock57 (Papadopoulos Korfiatis et al., 2022) contains 57 mock primary-care consultations with separate doctor and patient audio channels and transcripts; we use it to measure diarization and to test the role classifier out of domain.

**Speech recognition and diarization.** Whisper (Radford et al., 2023) is a large weakly-supervised ASR model; WhisperX (Bain et al., 2023) adds word-level alignment and integrates speaker diarization from pyannote.audio (Bredin et al., 2020). Diarization separates speakers but assigns them arbitrary labels, which is the gap our role classifier fills.
