# Blog Generator

Open this folder in VS Code. Install the dependencies in your Python virtual environment.

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and enter your own Gemini API key as `GOOGLE_API_KEY=your_key_here`.
Keep this file private.

```powershell
python -m streamlit run app.py
```

Enter a topic and audience. Review the research outline, then approve it to generate
a draft. Approve the draft to send it to the editor, or request up to three draft
revisions. Download the polished blog as Markdown.

- `state.py` stores the topic, outline, draft, feedback, and final blog.
- `agent.py` contains the Gemini prompts and converts responses to plain text.
- `graph.py` runs the agents and pauses at each human review.
- `app.py` renders the current step. It keeps the compiled graph and thread ID in
  Streamlit session state so button clicks can resume the same workflow.

The research stage generates an outline with Gemini. It does not browse or verify
sources. In-memory drafts are available for the current Streamlit session.
