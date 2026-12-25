### Summary

This subdirectory contains code related to my digital twin, an LLM capable of answering questions about my resume. It has the full pipeline - including parsing the PDF and chunking it to load it into a Chroma database. The twin answers in the first person, and it is instructed to say so when the resume does not contain the answer.

![Asking the digital twin about education](screenshots/convo1.PNG)

### Tools used

There are two tools available to the model (`gpt-5.4-nano`):
- **query_resume** does retrieval-augmented generation from the PDF file containing my resume
- **save_contact_info** allows people to leave their contact information if they want to chat with me

### How it works

At startup:
1. The text is extracted from `linkedin.pdf` and split into chunks of 100 words, with an overlap of 30 words.
2. The chunks are embedded with `text-embedding-3-small` and stored in a local Chroma database. The index is rebuilt on every start, so changes to the PDF are picked up after a restart.

For every message:
1. The model decides whether to answer directly or call a tool. `query_resume` returns the three most relevant chunks.
2. Tool results go back to the model until it gives a final answer, for at most 5 rounds of tool calls.
3. The question and the answer are logged to a local SQLite database.

### Setup

You need Python 3.12 or newer, [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

1. Install the dependencies from this directory:
   ```bash
   uv sync
   ```
2. Copy `.env.example` to `.env` and set `OPENAI_API_KEY`.

To create a twin of someone else, replace `linkedin.pdf` with their resume. The PDF must contain selectable text, as scanned pages are not read.

### Running

```bash
uv run app.py
```

The chat opens in your browser once the resume is indexed.

### Screenshots

A question the resume answers, and one it does not:

![Questions about music](screenshots/convo2.PNG)

Leaving contact information:

![Saving contact information](screenshots/convo3.PNG)

### Stored data

Two things are created in this directory at runtime, and both are ignored by git:
- **conversation_logs.db** is an SQLite database with a `logs` table for conversations and a `contact_requests` table for contact details
- **chroma_db/** contains the resume index

The SQLite database holds personal data in plain text, and the chat does not tell users that conversations are logged. Keep this in mind before making the app public.

### Modules written

The project is modularized (as it should be):
- **app.py** contains code for the Gradio-based web UI, the system prompt and the chat loop that runs the tools
- **database.py** contains code for setting up an SQLite database, as well as code for logging the conversations and contact details of interlocutors (in a separate table)
- **helpers.py** contains tool definitions
- **rag_engine.py** contains a RAGEngine class which contains methods for chunking the resume text, as well as retrieving the relevant context/chunks for a given question
- **tests/** contains tests that run without API keys or network access

### Tests

From the root of the repository:

```bash
uv run --no-project --with pytest python -m pytest mydigitaltwin/tests
```

### Limitations

- Contact requests are only saved to the database; no notification is sent.
- Email addresses are not validated.
- The app has no login or rate limiting.
