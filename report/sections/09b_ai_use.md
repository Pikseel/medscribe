<!-- owner: Kişi 4 (Akif) creates the section; each member writes their own row (required by the syllabus). Replace your TODO with one or two sentences: which tool, what for, how you checked the output. -->
## Use of AI Tools

As the course policy requires, we disclose the AI assistants used in this project. Every member reviewed, ran and edited what the tools produced, and is responsible for the submitted work.

| Member | Tools and use |
|---|---|
| Alp Enes Şeker | Claude (Anthropic) helped me develop and debug the ASR and diarization pipeline and its evaluation, draft the text of Section 4 and build presentation slide 4. I ran the ASR and diarization experiments, reviewed and revised the text, and the reported numbers were checked against the repository's results files. |
| Yusuf Eren Nalbant | We used Claude (Anthropic) for planning and for dividing the tasks, and as support in writing code. For my part, this covered the role-classification code and its tests, the BERT, PriMock57 and diarization-noise experiments, the first pass of the 30-error review, and drafts of Section 5 and presentation slides 5–6. We went step by step, and at each step we checked what was being done and why before moving on. |
| Ali Iskif | Claude (Anthropic) helped implement and debug the note-generation module, the frozen prompt, the comparison/evaluation scripts and the Colab notebooks, and draft the report text. I ran the experiments with Qwen2.5-7B-Instruct and Qwen3.5-9B, re-ran the evaluation, and checked the notes and every reported number by hand. |
| Mehmet Akif Çavuş | Claude (Anthropic) helped draft and refactor the demo code and its tests, the build scripts for the report and the presentation decks, and the text of Sections 1–3 and 7–8, and assembled the final deck. Before submission, Claude and GPT-6.3 Astra (OpenAI) reviewed the deck and the results independently, and the error counts on slide 12 come from that review; every change was run and checked against the repository's results files before it was committed. |

The LLMs inside the system (Qwen2.5-7B-Instruct and Qwen3.5-9B) are part of the method, not writing aids, and are described in Section 6.
