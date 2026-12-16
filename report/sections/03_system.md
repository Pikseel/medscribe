<!-- owner: Kişi 4 (Akif) -->
## 3 System Overview

MedScribe is four independent modules connected by one data format (Figure 1).

```
audio ──► 1 ASR + diarization ──► 2 speaker roles ──► 3 SOAP note ──► 4 demo
          asr/transcribe.py       roles/assign_roles.py  notes/generate_note.py  app/app.py
          (WhisperX, pyannote)    (TF-IDF + LR, ours)    (Qwen2.5-7B, frozen prompt)  (Gradio)
text  ─────────────────────────────┘
```
*Figure 1. Pipeline. Text input enters at step 2 with speakers written as `A:` / `B:`.*

**One function per module.** Each module is a single Python function:

| Module | Function | Fills |
|---|---|---|
| 1 ASR | `transcribe(audio_path) -> dialogue` | segments with `start`, `end`, `speaker`, `text` |
| 2 Roles | `assign_roles(dialogue) -> dialogue` | `role`, `role_prob` (probability the speaker is the doctor) |
| 3 Notes | `generate_note(dialogue, role_field) -> note` | `S`, `O`, `A`, `P`; `role_field` = `"role"`, `"gold_role"` or `None` |

**Shared format.** Every module reads and writes the same JSON object, one file per dialogue: a header (`dialogue_id`, `source`, `reference_note`) and a list of segments, each with `id`, `start`, `end`, `speaker`, `gold_role`, `role`, `role_prob` and `text`. Unknown values are `null`; fields are never removed. Roles are only `"Doctor"`, `"Patient"` or `null`. `gold_role` carries the dataset label where one exists, so the same file supports both evaluation and the demo. A checker, `common/format.py`, validates every file before it is committed (`python -m common.format file.json`).

**Working independently.** The format was agreed in the first week, together with a sample dialogue and mock versions of `assign_roles` and `generate_note` (`common/`). Each member developed and tested their module against the sample and the mocks, in their own folder, and the real modules replaced the mocks one import at a time. Nobody waited for another member's output, and integration took one change per module.

**Running the pipeline.** `app/pipeline.py` calls the three functions in order. For text it first converts `A: …` / `B: …` lines into the shared format; for audio it calls `transcribe`. The role module needs only a CPU; the note module runs the 4-bit model on a Colab T4 GPU (`transformers` backend) or locally through Ollama, and ASR runs on the same Colab GPU.
