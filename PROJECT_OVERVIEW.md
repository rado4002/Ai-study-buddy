# AI Study Buddy Project Overview

## Purpose

Local-first study assistant for learning from uploaded PDF, DOCX, and TXT documents.

## Core Workflow

```text
Document -> Lesson Map -> Explanation -> Quiz -> Correction -> Review
```

## Users

- Secondary school learner: simple language, short steps, everyday examples.
- University CS learner: technical language, code-aware examples, deeper reasoning.

## MVP Scope

- Streamlit UI.
- SQLite app data.
- ChromaDB vector store.
- Local embeddings with sentence-transformers.
- Local LLM through Ollama.
- Grounded Q&A from uploaded documents.
- Lesson maps, level-based explanations, quizzes, corrections, weak topic review.

## Out Of Scope

- Paid API dependency.
- Authentication, payments, cloud deployment.
- Mobile, video, YouTube, OCR, voice assistant, advanced dashboard.

## Success Criteria

- Upload, extract, chunk, embed, and retrieve supported documents locally.
- Answer questions from retrieved document context.
- Adapt explanations, quizzes, and corrections to learner level.
- Persist quiz results and weak topics in SQLite.
