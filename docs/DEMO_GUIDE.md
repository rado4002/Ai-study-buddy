# Demo Guide

This guide walks through a practical demo of AI Study Buddy as a local-first portfolio project.

## Before The Demo

1. Start Ollama.
2. Make sure the default model is available:

```powershell
ollama pull qwen3:4b
```

3. Start the app:

```powershell
streamlit run app.py
```

## Demo Flow

### 1. Choose A Profile And Subject

Select a learner profile and a subject. Profiles affect the tone and depth of generated learning support.

### 2. Upload A Document

Upload a PDF, DOCX, or TXT file. The app stores uploads locally under `data/uploads/`.

### 3. Process The Document

Process the upload. The app extracts text, chunks it, creates embeddings, and stores chunk data in local ChromaDB.

### 4. Ask A Grounded Question

Ask a question that should be answerable from the uploaded document. The app retrieves relevant chunks and uses the local Ollama model to answer from that context.

Good demo point: explain that responses are intended to be grounded in uploaded material, not generic web knowledge.

### 5. Generate An Explanation Or Lesson Map

Generate an explanation or lesson map from the processed document. This shows how the same retrieval pipeline supports multiple study modes.

### 6. Generate A Quiz

Generate a grounded quiz. The quiz service retrieves document context, builds a quiz prompt, calls the local LLM, and parses question records.

### 7. Answer A Quiz Question

Enter a learner answer and use the Check Answer flow. The app first validates that the answer is not empty.

### 8. Show Answer Evaluation Feedback

The answer is checked through `services/answer_evaluation/quiz_adapter.py`. The adapter maps Answer Evaluation output into the existing correction payload used by the UI and persistence layer.

Useful points to mention:

- `CORRECT` maps to `correct`.
- `PARTIALLY_CORRECT` and `MISSING_KEY_CONCEPT` map to `partial`.
- `MISCONCEPTION`, `INCORRECT`, and `OFF_TOPIC` map to `incorrect`.
- Existing LLM correction remains available as a fallback if adapter evaluation fails.

### 9. Show Persistence And Weak-Topic Review

After feedback is saved, quiz results are stored in SQLite. Incorrect or partial answers can update weak-topic tracking, which supports later review.

### 10. Explain Evaluation Evidence

The frozen reviewed benchmark v3 is evidence-only. It supports evaluation and documentation, but it is not used as runtime logic by the Streamlit app.

## What To Emphasize

- Local-first design.
- Document-grounded learning flow.
- RAG pipeline with ChromaDB and local embeddings.
- Local LLM generation through Ollama.
- Adapter-based Answer Evaluation integration.
- Fallback-first answer checking.
- SQLite persistence and weak-topic tracking.
- Honest limitations and future work.

## What Not To Claim

- Do not claim production deployment is complete.
- Do not claim authentication or cloud infrastructure exists.
- Do not claim a trained/fine-tuned classifier exists.
- Do not claim browser-driven Streamlit E2E validation exists.
- Do not claim the benchmark is used at runtime.
- Do not claim context-aware answer evaluation is implemented.
- Do not claim standalone flashcards or LLM document summarization exists.
