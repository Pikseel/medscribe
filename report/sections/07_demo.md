<!-- owner: Kişi 4 (Akif) -->
## 7 Demo

The demo (`app/app.py`, Gradio) runs the whole pipeline in a browser. The user either pastes a conversation with speakers marked `A:` / `B:` or uploads or records English audio. The output shows:

- the transcript, coloured by predicted role (doctor blue, patient green), with each speaker's probability of being the doctor and, for audio, the time stamps;
- the SOAP note written with the predicted roles;
- optionally, the note written from the same transcript **without** speaker labels, side by side: the research question as a live comparison;
- the raw dialogue in the shared JSON format.

![Demo transcript with predicted roles](figures/demo_roles_warning.png){width=65%}

*Figure 2. Roles predicted for a four-utterance conversation (the interface is in Turkish: Doktor = Doctor, Hasta = Patient). The yellow box is the role module's warning that decisions on dialogues shorter than ten utterances are unreliable (Section 5).*

**Failure handling.** The interface reports which modules are live (real or mock) at the top. The role module's warnings (very short dialogue, only one speaker found by diarization) are shown above the transcript rather than hidden in a log. If the LLM cannot be reached, the demo shows a sample note and says so, instead of failing during a live presentation. The audio tab is disabled with an explanation when WhisperX is not installed.

**Running it.** `app/demo_colab.ipynb` sets everything up on a Colab T4 GPU: it installs the dependencies, optionally installs WhisperX with a Hugging Face token stored as a Colab secret, trains the role classifier (about ten seconds), warms up the LLM and prints a public `gradio.live` link. Without a GPU, `MEDSCRIBE_NOTES=mock python -m app.app` runs the same interface with the real role classifier and a mock note.

**Tests.** `app/test_app.py` (13 tests, no GPU needed) covers text parsing, the text and audio paths, the with/without-roles comparison, the warning display and the LLM fallback; the role module has its own tests (`roles/test_assign_roles.py`).

> **TODO (Kişi 4):** add one screenshot of the Colab run with a real LLM note (both notes side by side).
