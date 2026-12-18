# Final ablation — with vs without Doctor/Patient labels on the 40 frozen test dialogues

Models: **Qwen2.5-7B-Instruct** (4-bit; the exploratory model) and **Qwen3.5-9B** (4-bit, text-only,
thinking disabled; the latest Qwen that fits a T4). Same frozen prompt (`notes/istem_v1.txt`),
temperature 0, same dialogues and conditions as the exploratory run.

40 ACI-Bench test dialogues (`roles/predicted/test/`, 2,032 utterances) × 3 conditions
(`rollu` gold labels, `rolsuz` no labels, `predicted` classifier labels) × 2 models = **240 notes**.
Outputs: `notes/final_outputs/` (Qwen2.5) and `notes/final_outputs_qwen35/` (Qwen3.5).
Metrics: `results/kisi3_final_notes.md` (ROUGE + structural + paired bootstrap 2,000 resamples, seed 0),
`results/kisi3_final_bertscore.md` (BERTScore, bert-base-uncased).

## Headline

**Labels do not improve the note on the test set.** With Qwen2.5-7B they lower ROUGE; with Qwen3.5-9B
they make no measurable difference. No structural metric changes significantly for either model.

| Model | Condition | R-1 | R-2 | R-L | chars | ratio | S first person | ASR |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B | rollu (gold labels) | 0.427 | 0.172 | 0.254 | 1,486 | 29% | 1.5/6.1 | 0.8 |
| Qwen2.5-7B | rolsuz (no labels) | 0.460 | 0.193 | 0.271 | 1,360 | 26% | 0.7/7.4 | 0.6 |
| Qwen2.5-7B | predicted labels | 0.427 | 0.171 | 0.254 | 1,488 | 29% | 1.5/6.1 | 0.8 |
| Qwen3.5-9B | rollu (gold labels) | 0.530 | 0.224 | 0.313 | 1,640 | 31% | 0.0/10.0 | 0.0 |
| Qwen3.5-9B | rolsuz (no labels) | 0.525 | 0.226 | 0.318 | 1,624 | 31% | 0.0/9.7 | 0.1 |
| Qwen3.5-9B | predicted labels | 0.528 | 0.224 | 0.313 | 1,632 | 31% | 0.0/10.0 | 0.0 |

Paired differences (rollu − rolsuz), 95% bootstrap CI over the 40 dialogues:

| Metric | Qwen2.5-7B | Qwen3.5-9B |
|---|---|---|
| R-1 | −0.033 [−0.053, −0.014] | +0.005 [−0.007, +0.016] |
| R-2 | −0.021 [−0.033, −0.010] | −0.002 [−0.010, +0.006] |
| R-L | −0.017 [−0.028, −0.005] | −0.005 [−0.014, +0.004] |
| note/transcript ratio | +0.027 [−0.001, +0.058] | +0.001 [−0.011, +0.013] |
| first-person S sentences | +0.78 [−0.33, +1.95] | 0.00 |
| ASR artefacts | +0.30 [−0.28, +0.90] | −0.10 [−0.30, 0.00] |

- Qwen2.5-7B: labels lower R-1/R-2/R-L (all CIs exclude 0); per dialogue, rolsuz has the higher R-1 in 27 of 40.
- Qwen3.5-9B: ROUGE is higher overall (0.530 vs 0.427 R-1) and flat between conditions; no echo flags.
- Structural differences are in the expected direction for Qwen2.5 (longer, more first-person S, more ASR
  artefacts with labels) but their CIs include 0 — the earlier `aci_003` echo does not become a mean shift.
- A second independent Qwen2.5 run under a different `transformers` version gave the same direction:
  0.437 vs 0.469 R-1 (Δ −0.031, CI [−0.050, −0.014]).

## Predicted vs gold labels

The classifier agrees with the gold tags on 39 of 40 test dialogues; the S/O/A/P text of those 39
predicted-role notes is **identical** to the rollu notes. Only `D2N114` differs (ACI-Bench gold tags swapped between the two
speakers; the classifier is right). On `D2N114` the note changes slightly: Qwen2.5 R-1 0.425 → 0.433;
Qwen3.5 0.548 → 0.476. Fixing one mislabelled dialogue does not move the aggregate.

## Manual spot-check (examples)

- **Echo with labels (Qwen2.5, `D2N120`).** rollu: 3,860 chars, 79% of the transcript, 19 of 28 S
  sentences first person, opens `i've been better my primary care doctor wanted me to see you…`. rolsuz:
  2,473 chars, 51%, 4 of 17. `D2N120_rollu` is a near-verbatim transcript; it scores R-1 0.34 vs 0.46 for rolsuz.
- **Style shift (Qwen2.5, `D2N127`, `D2N111`).** rollu writes telegraphic note-items (`neck pain since
  February car crashes, pain level 12/10, …`); rolsuz writes full sentences, closer to the prose reference
  note. The ROUGE gap (0.274 vs 0.419; 0.320 vs 0.474) is partly this style difference.
- **Number errors persist across conditions (`D2N110`).** Transcript: `blood pressure is one ten over
  sixty five`. Qwen2.5 rollu writes `140/65` (wrong); rolsuz writes `110/65` (right). Qwen3.5 writes
  `106/65` (wrong) in both conditions. Same class as the exploratory `one eighteen over seventy two → 180/72`.
- **Placeholder sections are rare.** Only `D2N100` (Qwen3.5 rollu/predicted: `Vitals not mentioned in the
  transcript.`) and `D2N112` (Qwen2.5 rolsuz) contain the "not mentioned" placeholder; no section is empty.
- **Echo flags (ratio ≥ 50%, first-person S ≥ 2, or ≥ 3 ASR artefacts).** Qwen2.5: 8/40 rollu, 6/40 rolsuz,
  8/40 predicted; Qwen3.5: 1/40 in each condition (one ratio flag at 51%, no first-person or ASR flags).

## Interpretation

Role labels are an information-control device, not an automatic improvement for prompt-only note
generation. On the frozen test set they did not help either model: with Qwen2.5 they induced terser and
sometimes echoing notes that overlap the reference less; with Qwen3.5 the model ignored the labels'
distraction and both conditions produced clean third-person notes. The exploratory 3-dialogue impression
(true on `aci_002`, harmful on `aci_003`) does not generalise to a positive mean effect.

Limitations: 40 dialogues, one greedy generation per input, no replicate seeds; ROUGE rewards overlap with
one prose reference and the manual check is a targeted spot-check, not an annotated error audit across
all 240 notes; Qwen3.5 is a larger, newer model, so the model comparison is not size-controlled.
