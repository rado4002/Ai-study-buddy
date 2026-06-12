# Software Requirements Specification

## Functional Requirements

- Run as a local Streamlit app.
- Support learner levels: secondary school, university CS.
- Accept uploads with extensions `.pdf`, `.docx`, `.txt`.
- Extract readable text from supported files.
- Chunk extracted text with metadata.
- Generate embeddings using sentence-transformers.
- Store vectors and chunk metadata in ChromaDB.
- Store app records in SQLite.
- Use Ollama for local LLM generation.
- Provide lesson map, explanation, Q&A, quiz, correction, and review modes.

## Rules

- Uploaded documents are the source of truth for study answers.
- Responses must not claim unsupported content as document-grounded.
- Data stays local by default.
- Paid APIs are not required or configured for MVP.

## File Handling

- Reject unsupported extensions before processing.
- Save uploads under `data/uploads/`.
- Show a clear error for unreadable or empty extracted text.
- Do not execute uploaded files.

## Learner Profiles

- Secondary school: simple wording, short steps, everyday examples.
- University CS: technical vocabulary, code examples, comparisons, deeper reasoning.
- Profile affects explanations, quizzes, and corrections.

## Study Modes

- Lesson map: topics, concepts, difficult terms, suggested questions.
- Explanation: selected content explained by profile level.
- Q&A: retrieve chunks, build grounded prompt, call Ollama.
- Quiz: generate questions from document context.
- Correction: compare learner answer with expected content and assign score/topic.
- Review: list weak topics and revision suggestions.

## Error Handling

- Missing document: prompt upload.
- Unsupported file: list accepted types.
- Insufficient retrieval context: state the uploaded material lacks enough information.
- Ollama unavailable or model missing: show local setup guidance.
- Internal error: show concise UI message; keep stack traces out of UI.
