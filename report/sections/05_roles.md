<!-- owner: Kişi 2 (Yusuf Eren Nalbant) -->
## 5 Speaker-Role Classification

**Task and data.** Diarization returns arbitrary labels (`SPEAKER_00`, `SPEAKER_01`); this module decides which speaker is the doctor from what each one says. We use ACI-Bench (Yim et al., 2023), whose transcripts mark every turn with a `[doctor]` or `[patient]` tag; the tag is the training label and is removed from the input. We train on the 67 encounters of the training split (3,733 utterances), use the 20 validation encounters (1,012 utterances) as a development set, and report on a frozen test set, the 40 encounters (2,032 utterances) of `clinicalnlp_taskB_test1`. Splits are by encounter, so no conversation appears on both sides. Lines tagged `[patient_guest]` (38 in dev, 50 in test) are dropped, which leaves two encounters with doctor lines only: D2N076 in dev and D2N099 in test.

**Method.** All utterances of one speaker are joined into one document, which gives 134 training documents. Each document is represented by TF-IDF features over word 1–2-grams and character 3–5-grams (9,782 + 16,751 = 26,533 features) and classified by logistic regression with balanced class weights. Speaker names are never a feature. The highest-weighted words are easy to interpret: "your", "any", "have you" and "go ahead" point to the doctor; "my", "yes", "no" and "'ve been" to the patient. Some are specific to the dataset, such as "hey dragon", which doctors in ACI-Bench say to a dictation assistant; the out-of-domain test below checks that the model does not depend on them.

**Decision rule.** The model gives P(Doctor) for each speaker. With two speakers the two probabilities are normalised against each other, so exactly one becomes the Doctor. With three or more, which happens when diarization splits a voice, the speaker with the highest P(Doctor) is the Doctor and the others are Patients. With a single speaker a 0.5 threshold is used and the module warns that diarization did not separate the voices. It also warns when the dialogue has fewer than ten utterances.

**Baselines and BERT.** We compare with two rules: the first speaker is the doctor, and the speaker who says "you" more often is the doctor. As a neural alternative we fine-tuned `bert-base-uncased` (Devlin et al., 2019) on single utterances with fixed hyperparameters (2 epochs, learning rate 2e-5, batch size 16, maximum length 128) and three seeds; for a speaker-level decision its P(Doctor) is averaged over the speaker's utterances. A TF-IDF model trained on single utterances gives the matching comparison.

| System | Utterance acc., test | Speaker acc., dev | Speaker acc., test |
|---|---|---|---|
| **TF-IDF + LR, speaker text pooled (used)** | – | 95.0% | **97.5%** [92.5, 100] |
| TF-IDF + LR, per utterance | 86.8% [82.7, 90.4] | 95.0% | 97.5% [92.5, 100] |
| BERT, per utterance (mean of 3 seeds) | **88.1%** (87.7–88.5) | 90.0% † | 95.0% † |
| Rule: more "you" | – | 95.0% | 97.5% [92.5, 100] |
| Rule: first speaker | – | 100% | 95.0% [87.5, 100] |

*Table 5.1. Role classification on ACI-Bench (20 dev and 40 test encounters). Square brackets: 95% bootstrap CI over encounters (2,000 resamples, seed 0); round brackets: range over seeds. † The BERT script counts the two doctor-only encounters as errors. On the encounters with both speakers, BERT and our model are equal: 18 of 19 in dev and 38 of 39 in test.*

**Results.** Our model finds the doctor in 39 of 40 test encounters (Table 5.1). BERT is 1.3 points better on single utterances, but every seed lies inside the confidence interval of the TF-IDF model, and at the speaker level it is not better. Its lower score in Table 5.1 comes from D2N099, which has no patient lines, so the BERT script has nothing to compare and counts it as an error; on the 39 test encounters with both speakers, every BERT seed and our model find the doctor in 38. BERT brings no gain where the pipeline needs it, so we keep the TF-IDF model, which is 1.1 MiB and runs on a CPU. The "you" rule is as accurate as our model on this test set: full two-party consultations are an easy case, and 40 encounters cannot separate the better systems. Five-fold cross-validation on the training split, where each speaker is classified alone without the two-speaker constraint, gives 92.5% ± 4.9.

**Out of domain.** We applied the model, without retraining, to the 57 transcripts of PriMock57 (Papadopoulos Korfiatis et al., 2022), which are British primary-care consultations. It is correct on all 57, as is the "you" rule; the first-speaker rule falls to 70.2%. The amount of text is what matters (Table 5.2): with only the first four utterances accuracy is 70.2%, and it reaches 98.2% with ten. This is the reason for the ten-utterance warning.

| First utterances kept | 2 | 4 | 6 | 10 | 20 | all |
|---|---|---|---|---|---|---|
| Speaker accuracy | 45.8% | 70.2% | 91.2% | 98.2% | 100% | 100% |

*Table 5.2. Speaker accuracy on PriMock57 by dialogue length (57 consultations; 48 for two utterances, where both speakers must have spoken).*

**Effect of diarization errors.** We simulated diarization errors on the first five minutes of each PriMock57 transcript by giving utterances to the wrong speaker at the rates measured in Section 4 (12.2% below one second, 3.3% otherwise), and at two, four and six times these rates, with 20 random seeds each. The doctor is still identified in every consultation up to four times the measured rates, and in 99.6% at six times. Utterance-level role accuracy is 95.5%, 91.2%, 82.3% and 76.3%, equal to within 0.1 point to what a perfect role decision would give. After ASR, wrong roles therefore come almost entirely from diarization, not from the classifier. The simulation treats errors as independent, whereas real errors cluster around interruptions. On the one real ASR transcript in our repository (three minutes of one consultation) both speakers receive the right role and 56 of 64 segments (87.5%) end up with the correct one.

**Error analysis.** The per-utterance TF-IDF model makes 269 errors on the test set. An LLM (Claude) read a random sample of 30 of them in context and assigned each to a category: 17 are short back-channels ("okay", "bye") that carry no role information, 3 are patients addressing the doctor as "you", 5 are errors in the dataset's own tags, and 5 fit none of these: four are clear doctor lines that the model missed (three questions and a treatment recommendation) and one is a closing remark either speaker could make. BERT helps with patients' questions (18 → 8 errors) and patients' use of "you" (42 → 34) but not with back-channels (97 → 101). Pooling a speaker's utterances solves most of this, because a few informative sentences outweigh many uninformative ones.

The label errors also explain the speaker-level results. In D2N114, our only test error, the `[doctor]` and `[patient]` tags are swapped for nearly the whole conversation: the speaker tagged as patient says "i know you were sent here by your pcp". D2N082, our only development error, has the same problem. We did not change the frozen test set, so the reported accuracy stays 97.5%.

**Limitations.** The model is trained on English and is not usable on Turkish. It assumes one doctor per conversation and labels everyone else, including a relative or a nurse, as Patient. Very short dialogues are unreliable, and real ASR output was tested on one recording only.
