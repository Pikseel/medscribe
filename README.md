# MedScribe

Speaker roles and SOAP notes from doctor–patient conversations. CSE 484 / 654 term project, Team 17.

**Research question:** do Doctor / Patient speaker labels improve the SOAP note an LLM writes from a transcript?

## Reproduce the main results table

Needs Python 3.12 or newer, `make` and an internet connection. No GPU.

```bash
git clone https://github.com/Pikseel/medscribe.git
cd medscribe
make table
```

This creates `.repro-venv`, installs the pinned packages, downloads the ACI-Bench test split, scores the 240 saved notes and writes `results/main_table.md` and `results/main_table.csv`. Without `make`:

```bash
python3 -m venv .repro-venv
.repro-venv/bin/python -m pip install -r requirements.txt
.repro-venv/bin/python -m eval.main_table
```

The table is computed from the saved notes in `notes/final_outputs/` (Qwen2.5-7B) and `notes/final_outputs_qwen35/` (Qwen3.5-9B). Writing the notes again needs a GPU, see below.

## Library versions

| Part | Versions |
|---|---|
| Main table, role model (CPU) | Python 3.12.4, numpy 2.5.4, scipy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0, rouge-score 0.1.2 (all pinned in `requirements.txt`) |
| Notes (Colab T4) | transformers ≥ 5.27 for Qwen3.5, bitsandbytes, accelerate. **Exact versions of the final run: not recorded** |
| ASR (Colab T4) | whisperx, pyannote.audio. **Exact versions of the final run: not recorded** |
| BERT comparison | `roles/requirements-bert.txt` |

## Seeds

| Step | Seed |
|---|---|
| Bootstrap confidence intervals (2,000 resamples) | 0 |
| Role model (logistic regression) | 42 |
| BERT fine-tuning | 0, 1, 2 |
| Simulated diarization errors | 0–19 |
| Note generation | none: greedy decoding |

## Data

The datasets are not part of our work and must be taken from their official sources. The scripts download what they need on the first run.

| Dataset | Source | Licence | Used for |
|---|---|---|---|
| ACI-Bench | https://github.com/wyim/aci-bench (`data/challenge_data`: `train`, `valid`, `clinicalnlp_taskB_test1`) | CC BY 4.0 | role model (67 train / 20 dev / 40 test), notes (the same 40 test dialogues) |
| PriMock57 | https://github.com/babylonhealth/primock57 | CC BY 4.0 | ASR and diarization (20 consultations), out-of-domain role test (57) |

## Other results

| Result | Command | Output |
|---|---|---|
| Role model, rules, per-utterance ablation | `python -m roles.train_roles`, then `python -m eval.role_eval` | `results/kisi4_role_eval.json` |
| BERT comparison | `python -m eval.bert_role_eval` | `results/kisi2_bert_role_eval.json` |
| PriMock57 role test, diarization noise | `python -m eval.primock_role_eval` | `results/kisi2_primock_role_eval.json` |
| All paired contrasts, per-note values | `python -m notes.eval_final --notes-dir notes/final_outputs notes/final_outputs_qwen35` | `results/kisi3_final_notes.md`, `.csv` |
| Errors in the notes, to check by hand | `python -m eval.note_errors` | `results/note_errors_to_check.csv` |
| Diarization accuracy (GPU) | `asr/asr_deneyleri.ipynb` | `results/kisi1_eval_small.csv`, `kisi1_eval_medium.csv` |
| Word error rate (GPU) | `asr/wer_eval.py` on Colab | `results/kisi1_wer_small.csv` |
| Write the notes again (GPU, Colab T4) | `python -m notes.run_final --model qwen2.5 --force` and `--model qwen3.5 --force`, or `notes/colab_final.ipynb` | `notes/final_outputs*/` |

## Repository

| Folder | Content |
|---|---|
| `asr/` | speech to text with speakers: `transcribe()` (WhisperX + pyannote) |
| `roles/` | speaker roles: `assign_roles()` (TF-IDF + logistic regression), training, tests |
| `notes/` | SOAP notes: `generate_note()` with the frozen prompt `istem_v1.txt`, saved notes, evaluation |
| `eval/` | main table, role evaluation, BERT and PriMock57 comparisons |
| `app/` | Gradio demo (text or audio), Colab notebook, tests, slide builders |
| `common/` | shared JSON format and checker, sample dialogue, mock functions |
| `results/` | metric files and presentations |
| `paper/` | final paper (LaTeX, IEEE Access template) and its figures |
| `report/` | earlier report draft |

File names use a few Turkish words: `kisi1`–`kisi4` = team member 1–4, `rollu` = with gold labels, `rolsuz` = no labels, `istem` = prompt.

```python
transcribe(audio_path)              -> dialogue   # asr/transcribe.py
assign_roles(dialogue)              -> dialogue   # roles/assign_roles.py
generate_note(dialogue, role_field) -> note       # notes/generate_note.py  role_field: "role" | "gold_role" | None
```

## Demo

Colab: open `app/demo_colab.ipynb`, choose a T4 GPU and run the cells in order; the last cell prints a `gradio.live` link. Audio input needs a Hugging Face token saved as the Colab secret `HF_TOKEN`.

Local, without a GPU (real role model, sample note):

```bash
pip install gradio scikit-learn joblib
python -m roles.train_roles
MEDSCRIBE_NOTES=mock python -m app.app
```

Tests: `python -m pytest app/test_app.py roles -q`

References: [`REFERENCES.md`](REFERENCES.md)
