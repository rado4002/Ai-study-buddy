# Agent Rules

## Constraints

- Keep the MVP local-first, free-first, and Python-based.
- Use Python, Streamlit, SQLite, ChromaDB, PyMuPDF, python-docx, sentence-transformers, Ollama.
- Support only PDF, DOCX, and TXT uploads.
- Do not add paid APIs, auth, payments, cloud deployment, mobile, video, YouTube, OCR, voice, or advanced dashboard features.
- Do not send uploaded files, extracted text, learner answers, or embeddings to external APIs by default.

## Architecture Boundaries

- Streamlit UI: `app.py`.
- Configuration: `config.py`.
- SQLite setup: `database.py`.
- Shared data shapes: `models.py`.
- Prompt templates: `prompts.py`.
- Business logic: `services/`.
- SQLite access: `repositories/`.
- Uploads: `data/uploads/`.
- ChromaDB: `data/chroma/`.
- Tests: `tests/`.
- Docs: `docs/`.

## Learning Behavior

- Ground answers in uploaded document context.
- Insufficient context response: state that the uploaded material does not contain enough information.
- Secondary school profile: simple words, short steps, everyday examples, basic practice.
- University CS profile: technical terms, code examples, comparisons, deeper reasoning.

## Work Rules

- Follow `WORKFLOW.md`.
- Track progress in `TASKS.md`.
- Prefer small, testable increments.
- Keep documents and code scoped to MVP implementation needs.
