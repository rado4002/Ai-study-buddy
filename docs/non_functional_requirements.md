# Non-Functional Requirements

## Performance

- Target small to medium study documents.
- Cache embedding model load.
- Retrieval should be fast after indexing.
- Large documents may process slowly in MVP.

## Reliability

- LLM failures must not delete processed documents or vectors.
- Extraction failures must not leave partial SQLite records as complete documents.
- Missing Ollama server or model must produce recoverable errors.

## Maintainability

- Keep UI, services, repositories, prompts, and config separated.
- Keep module responsibilities aligned with `docs/system_design.md`.
- Add focused tests for extraction, chunking, retrieval, persistence, and weak topics.

## Privacy

- Store uploads, extracted data, vectors, and quiz results locally by default.
- Do not require external APIs.
- Do not commit local databases, uploads, vectors, `.env`, or secrets.

## Offline Behavior

- App can run offline after dependencies and Ollama models are installed.
- Dependency installation and model pulls require internet access.

## File Size Assumption

- MVP supports normal notes, handouts, chapters, and small course documents.
- Batch processing for very large documents is outside the initial implementation.
