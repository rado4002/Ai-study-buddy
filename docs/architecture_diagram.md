# Architecture Diagram

## Purpose

This document shows the current AI Study Buddy MVP architecture as an end-to-end local AI workflow. It connects the Streamlit UI, document processing pipeline, retrieval pipeline, prompt construction, local Ollama LLM generation, and local persistence layers used by the project.

## Architecture Diagram

```mermaid
flowchart LR
    user[User / Learner]

    subgraph ui["UI and Controller"]
        streamlit[Streamlit UI]
        app[app.py<br/>UI handlers and MVP controller]
        profiles[Learner profile selection<br/>Secondary School / University CS]
    end

    subgraph document_pipeline["Document Processing Pipeline"]
        upload[PDF / DOCX / TXT upload]
        uploads[data/uploads/<br/>local uploaded files]
        extractor[services/text_extractor.py<br/>text extraction]
        chunker[services/chunker.py<br/>page-aware chunking]
        embed_docs[services/embeddings.py<br/>chunk embeddings]
    end

    subgraph storage["Local Persistence"]
        sqlite[(SQLite<br/>student_profiles, subjects,<br/>documents, quiz_results,<br/>weak_topics)]
        chroma[(ChromaDB<br/>chunk text, embeddings,<br/>metadata, stable ids)]
    end

    subgraph rag["Retrieval and RAG"]
        embed_query[services/embeddings.py<br/>query/topic embedding]
        retriever[services/vector_store.py<br/>search_chunks top-k retrieval<br/>optional document_id filter]
        guard[Ask Mode insufficient-context guard<br/>no usable chunks -> fallback response]
        rag_service[services/rag.py<br/>Ask and Explanation orchestration]
        quiz_service[services/quiz.py<br/>Quiz generation and correction]
    end

    subgraph prompt_llm["Prompt and Local LLM"]
        prompts[prompts.py<br/>grounding, profile style,<br/>quiz and correction prompts]
        ollama[services/llm.py<br/>Ollama local LLM]
    end

    subgraph outputs["UI Outputs"]
        ask_output[Grounded answer<br/>and source chunks]
        explanation_output[Profile-based explanation<br/>and source chunks]
        quiz_output[Generated quiz<br/>questions and answer guide]
        correction_output[Correction feedback<br/>status, reasoning, next step]
    end

    user --> streamlit --> app
    profiles --> app

    app --> upload --> uploads
    upload --> extractor --> chunker --> embed_docs --> chroma
    app --> sqlite
    chunker --> sqlite

    app --> embed_query --> retriever
    retriever --> chroma
    retriever --> guard

    guard -->|usable context| rag_service
    guard -->|no usable context| ask_output
    rag_service --> prompts --> ollama
    ollama --> ask_output
    ollama --> explanation_output

    app --> quiz_service
    quiz_service --> embed_query
    quiz_service --> prompts
    prompts --> ollama
    ollama --> quiz_output
    ollama --> correction_output
    quiz_service --> sqlite

    ask_output --> streamlit
    explanation_output --> streamlit
    quiz_output --> streamlit
    correction_output --> streamlit
```

## Component Notes

- UI layer: `app.py` contains the Streamlit interface, learner profile selection, document upload controls, mode rendering, and session-state handling.
- Orchestration/controller layer: current orchestration is mostly inside `app.py`, which calls service modules for extraction, chunking, embedding, retrieval, quiz generation, correction, and persistence.
- Document processing pipeline: uploaded PDF, DOCX, and TXT files are saved locally, extracted with `services/text_extractor.py`, chunked with `services/chunker.py`, embedded with `services/embeddings.py`, and stored in ChromaDB.
- Retrieval layer: `services/vector_store.py` stores and searches chunks. Ask Mode, Explanation Mode, and Quiz Mode can pass `document_id` so retrieval is scoped to the active document when available.
- Prompt/LLM layer: `prompts.py` builds grounded prompts and learner-profile instructions. `services/llm.py` sends prompts to the configured local Ollama model.
- Output layer: Streamlit displays grounded answers, source chunks, learner-profile explanations, generated quiz questions, and correction feedback.
- Persistence/storage: SQLite stores structured records such as profiles, subjects, documents, quiz results, and weak topics. ChromaDB stores chunk text, embeddings, metadata, and stable chunk ids. Uploaded files stay under `data/uploads/`.

## Accuracy Notes

- This diagram reflects the current local MVP, not a larger production deployment.
- Some responsibilities are intentionally grouped inside `app.py` rather than separated into dedicated controller modules.
- The diagram is meant to clarify the implemented system architecture. It does not claim cloud hosting, authentication, external APIs, OCR, or production-scale services.
