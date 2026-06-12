"""Grounded Q&A orchestration."""

from typing import Any

from config import TOP_K_CHUNKS
from prompts import (
    ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE,
    INSUFFICIENT_CONTEXT_RESPONSE,
    build_explanation_prompt,
    build_grounded_qa_prompt,
)
from services.embeddings import embed_query
from services.llm import generate_response
from services.vector_store import search_chunks


class RAGError(ValueError):
    """Raised when a RAG request is invalid."""


def has_usable_context(chunks: list[dict[str, Any]]) -> bool:
    """Return True when retrieved chunks contain usable text for grounding."""
    return any(chunk.get("text", "").strip() for chunk in chunks)


def build_grounded_prompt(
    question: str,
    chunks: list[dict[str, Any]],
    profile_name: str,
    response_language: str | None = None,
) -> str:
    """Build a grounded prompt from retrieved chunks and learner profile."""
    if not question.strip():
        raise RAGError("Question cannot be empty.")
    if not has_usable_context(chunks):
        raise RAGError("Cannot build a prompt without context chunks.")
    return build_grounded_qa_prompt(question, chunks, profile_name, response_language)


def answer_question(
    question: str,
    student_profile: str,
    top_k: int | None = None,
    response_language: str | None = None,
    document_id: int | None = None,
) -> dict[str, Any]:
    """Answer a question using retrieved document context."""
    cleaned_question = question.strip()
    if not cleaned_question:
        raise RAGError("Question cannot be empty.")

    query_embedding = embed_query(cleaned_question)
    search_kwargs: dict[str, Any] = {}
    if document_id is not None:
        search_kwargs["document_id"] = document_id
    chunks = search_chunks(query_embedding, top_k or TOP_K_CHUNKS, **search_kwargs)

    if not has_usable_context(chunks):
        result = {
            "answer": ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE,
            "sources": [],
            "profile": student_profile,
        }
        if document_id is not None:
            result["document_id"] = document_id
        return result

    prompt = build_grounded_qa_prompt(
        cleaned_question,
        chunks,
        student_profile,
        response_language,
    )
    answer = generate_response(prompt)

    result = {
        "answer": answer,
        "sources": chunks,
        "profile": student_profile,
        "language": response_language,
    }
    if document_id is not None:
        result["document_id"] = document_id
    return result


def explain_topic(
    topic: str,
    student_profile: str,
    top_k: int | None = None,
    response_language: str | None = None,
    document_id: int | None = None,
) -> dict[str, Any]:
    """Explain a topic using retrieved document context."""
    cleaned_topic = topic.strip()
    if not cleaned_topic:
        raise RAGError("Explanation request cannot be empty.")

    query_embedding = embed_query(cleaned_topic)
    chunks = search_chunks(query_embedding, top_k or TOP_K_CHUNKS, document_id=document_id)

    if not has_usable_context(chunks):
        return {
            "explanation": INSUFFICIENT_CONTEXT_RESPONSE,
            "sources": [],
            "profile": student_profile,
        }

    prompt = build_explanation_prompt(
        cleaned_topic,
        chunks,
        student_profile,
        response_language,
    )
    explanation = generate_response(prompt)

    return {
        "explanation": explanation,
        "sources": chunks,
        "profile": student_profile,
        "language": response_language,
        "document_id": document_id,
    }
