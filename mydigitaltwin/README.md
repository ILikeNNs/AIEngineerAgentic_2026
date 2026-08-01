### Summary

This subdirectory contains code related to my digital twin, an LLM capable of answering questions about my resume. It has the full pipeline - including parsing the PDF and chunking it to load it into a Chroma database.

### Agents used

There are two tools used in the project:
- a tool that does retrieval-augmented generation from the PDF file containing my resume
- a tool that allows people to leave their contact information if they want to chat with me

### Modules written

The project is modularized (as it should be):
- **app.py** contains code for the Gradio-based web UI
- **database.py** contains code for setting up an sqlite database, as well as code for logging the conversations and contact details of interlocutors (in a separate table)
- **helpers.py** contains tool definitions
- **rag_engine.py** contains a RAGEngine class which contains methods for chunking the resume text, as well as retrieving the relevant context/chunks for a given question