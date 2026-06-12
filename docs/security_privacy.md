# Security and Privacy

## Local Data

- Uploads: `data/uploads/`.
- Vectors: `data/chroma/`.
- SQLite: `data/study_buddy.db`.
- Do not commit user uploads, vectors, local databases, `.env`, or secrets.

## Upload Rules

- Accept only PDF, DOCX, TXT.
- Validate extension before extraction.
- Treat uploaded content as private learner material.
- Never execute uploaded files.

## External Services

- No external API calls by default.
- Ollama and sentence-transformers run locally.
- Paid APIs are outside MVP scope.

## PII

- Documents may contain personal information.
- Store only data required for study workflow.
- Avoid logging full document text or learner answers.

## Deletion

- Deleting a document should remove its file record, quiz data, weak topics, and vector chunks.
- Delete local file copies when possible.
- Report deletion failures clearly.
