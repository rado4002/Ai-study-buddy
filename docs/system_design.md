# System Design

## Architecture

```text
Streamlit UI -> Services -> Repositories -> SQLite
                    |
                    -> ChromaDB
                    -> Ollama
```

## Modules

- `app.py`: Streamlit screens and user actions.
- `config.py`: paths, file types, chunk settings, model names.
- `database.py`: SQLite connection and schema initialization.
- `models.py`: shared data structures.
- `prompts.py`: prompt templates and fixed response strings.
- `services/text_extractor.py`: PDF, DOCX, TXT extraction.
- `services/chunker.py`: chunks and metadata.
- `services/embeddings.py`: local embedding model.
- `services/vector_store.py`: ChromaDB writes and similarity search.
- `services/llm.py`: Ollama calls and error handling.
- `services/rag.py`: retrieval, prompt assembly, grounded answers.
- `services/lesson_map.py`: lesson map generation.
- `services/quiz.py`: quiz generation and correction.
- `services/review.py`: weak topic calculation.
- `repositories/`: SQLite reads and writes.

## Document Processing Flow

1. Save upload to `data/uploads/`.
2. Extract text.
3. Create ordered chunks with metadata.
4. Generate local embeddings.
5. Store vectors and metadata in ChromaDB.
6. Store document records in SQLite.

## RAG Flow

1. Embed question.
2. Retrieve top chunks from ChromaDB.
3. Build prompt with learner level and retrieved context.
4. Call Ollama.
5. Return answer and source context summary.

## Storage

- SQLite: profiles, subjects, documents, sessions, quiz results, weak topics.
- ChromaDB: chunk text, embeddings, chunk metadata.
- Local files: uploaded source documents.

## Folder Structure

```text
app.py
config.py
database.py
models.py
prompts.py
services/
repositories/
tests/
docs/
data/uploads/
data/chroma/
```
