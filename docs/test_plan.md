# Test Plan

## Entry Criteria

- Foundation docs exist.
- Application skeleton exists for app-level tests.
- Test dependencies are installed.

## Unit Tests

- PDF extraction.
- DOCX extraction.
- TXT extraction.
- Unsupported file rejection.
- Empty text handling.
- Chunk order and metadata.
- SQLite repository reads and writes.
- Weak topic count updates.

## Integration Tests

- Upload -> extraction -> chunks -> document record.
- Chunks -> embeddings -> ChromaDB retrieval.
- Question -> retrieval -> grounded prompt.
- Quiz correction -> quiz result -> weak topic update.
- Ollama unavailable -> clear error.

## Manual Tests

- Secondary school document: lesson map, explanation, quiz, review.
- University CS document: technical Q&A and quiz.
- Compare learner profile output style.
- Restart app and confirm persisted weak topics.

## Acceptance Tests

- Full workflow runs locally for one supported document.
- Q&A does not answer beyond uploaded context.
- Correction returns score, feedback, expected answer, and topic.
- Weak topics persist after restart.
- No paid API key or cloud service is required.

## Test Data

- Short TXT note with three topics.
- Selectable-text PDF handout.
- DOCX notes with headings and paragraphs.
- CS note covering one algorithm or data structure.
