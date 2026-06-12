# Project Overview

## Problem

Students often use AI tools for study help, but generic answers can drift away from the material they actually need to learn. AI Study Buddy focuses on a smaller problem: helping a learner study from their own uploaded documents while keeping the workflow local by default.

## Solution

AI Study Buddy is a local Streamlit MVP that processes uploaded PDF, DOCX, and TXT documents, stores document chunks in ChromaDB, retrieves relevant context, and uses a local Ollama model to generate grounded learning support.

The app supports:

- profile and subject selection
- document upload and processing
- grounded Q&A
- grounded explanations
- lesson maps
- grounded quiz generation
- quiz answer checking
- SQLite quiz persistence
- weak-topic review

Answer Evaluation is integrated through `services/answer_evaluation/quiz_adapter.py`. The adapter maps evaluator output into the existing quiz correction payload and keeps the existing LLM correction fallback available.

## Target Users

- Secondary school learners who need simpler explanations, shorter steps, everyday examples, and basic practice.
- University CS learners who need more technical language, comparisons, code-aware examples, and deeper reasoning.
- Portfolio reviewers who want to see a complete local-first AI app with architecture, validation, and benchmark evidence.

## Architecture Summary

```text
Streamlit UI
-> document extraction
-> chunking
-> local embeddings
-> ChromaDB vector storage
-> RAG retrieval
-> Ollama generation
-> quiz generation
-> Answer Evaluation adapter
-> SQLite persistence and weak-topic tracking
```

The benchmark and training/evaluation artifacts under `training/answer_evaluation/` are evidence-only. They document evaluator behavior and benchmark discipline, but they are not runtime dependencies.

## Current Status

Implemented and validated:

- local document-processing workflow
- RAG-based grounded study support
- grounded quiz generation
- Answer Evaluation adapter integration
- LLM correction fallback
- quiz result persistence
- weak-topic tracking
- architecture documentation
- end-to-end function-level validation tests

Evidence-only:

- frozen reviewed benchmark v3
- v2 rollback baseline
- benchmark manifest and evaluation reports

## Limitations

- Not production deployed.
- No authentication or cloud infrastructure.
- No browser-driven Streamlit E2E validation yet.
- No trained or fine-tuned classifier currently exists.
- Benchmark v3 is evidence-only, not runtime logic.
- No dedicated evaluator diagnostic database columns.
- No context-aware answer evaluation using retrieved document context.
- No standalone flashcards.
- No LLM document summarization feature.

## Future Direction

Useful next steps:

- browser-driven Streamlit E2E validation
- optional subject threading into answer evaluation
- context-aware answer evaluation
- dedicated evaluator diagnostics persistence
- trained/fine-tuned classifier experiment
- deployment packaging
- clearer UI display for evaluator diagnostics
