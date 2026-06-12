import pytest

import services.rag as rag
from prompts import (
    ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE,
    INSUFFICIENT_CONTEXT_RESPONSE,
    build_explanation_prompt,
    build_grounded_qa_prompt,
)
from services.rag import RAGError, answer_question, explain_topic, has_usable_context


def test_empty_question_rejected():
    with pytest.raises(RAGError, match="Question cannot be empty"):
        answer_question("   ", "secondary school")


def test_no_context_returns_insufficient_context(monkeypatch):
    monkeypatch.setattr(rag, "embed_query", lambda question: [1.0, 0.0])
    monkeypatch.setattr(rag, "search_chunks", lambda embedding, top_k: [])

    result = answer_question("What is photosynthesis?", "secondary school")

    assert result == {
        "answer": ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE,
        "sources": [],
        "profile": "secondary school",
    }


def test_answer_question_does_not_call_llm_without_usable_context(monkeypatch):
    monkeypatch.setattr(rag, "embed_query", lambda question: [1.0, 0.0])
    monkeypatch.setattr(
        rag,
        "search_chunks",
        lambda embedding, top_k, **kwargs: [
            {"text": "   ", "metadata": {"document_id": 1}, "distance": 0.4},
            {"metadata": {"document_id": 1}, "distance": 0.5},
        ],
    )

    def fail_generate_response(prompt):
        raise AssertionError("LLM should not be called without usable context")

    monkeypatch.setattr(rag, "generate_response", fail_generate_response)

    result = answer_question(
        "What does the document say?",
        "secondary school",
        document_id=1,
    )

    assert result["answer"] == ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE
    assert result["sources"] == []
    assert result["document_id"] == 1


def test_has_usable_context_requires_nonempty_text():
    assert has_usable_context([{"text": "  A real source sentence.  "}])
    assert not has_usable_context([])
    assert not has_usable_context([{"text": "   "}, {"metadata": {"chunk_index": 1}}])


def test_answer_question_passes_document_id_when_available(monkeypatch):
    chunks = [
        {
            "text": "This document explains photosynthesis.",
            "metadata": {"document_id": 42, "chunk_index": 0},
            "distance": 0.1,
        }
    ]
    captured = {}

    monkeypatch.setattr(rag, "embed_query", lambda question: [1.0, 0.0])

    def fake_search_chunks(embedding, top_k, **kwargs):
        captured["embedding"] = embedding
        captured["top_k"] = top_k
        captured["kwargs"] = kwargs
        return chunks

    monkeypatch.setattr(rag, "search_chunks", fake_search_chunks)
    monkeypatch.setattr(rag, "generate_response", lambda prompt: "Grounded answer.")

    result = answer_question(
        "What does this document explain?",
        "secondary school",
        top_k=2,
        document_id=42,
    )

    assert captured["embedding"] == [1.0, 0.0]
    assert captured["top_k"] == 2
    assert captured["kwargs"] == {"document_id": 42}
    assert result["document_id"] == 42
    assert result["sources"] == chunks


def test_answer_question_preserves_fallback_without_document_id(monkeypatch):
    captured = {}

    monkeypatch.setattr(rag, "embed_query", lambda question: [1.0, 0.0])

    def fake_search_chunks(embedding, top_k, **kwargs):
        captured["kwargs"] = kwargs
        return []

    monkeypatch.setattr(rag, "search_chunks", fake_search_chunks)

    result = answer_question("What is photosynthesis?", "secondary school")

    assert captured["kwargs"] == {}
    assert "document_id" not in result
    assert result["answer"] == ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE


def test_explanation_no_context_returns_insufficient_context(monkeypatch):
    monkeypatch.setattr(rag, "embed_query", lambda topic: [1.0, 0.0])
    monkeypatch.setattr(rag, "search_chunks", lambda embedding, top_k, **kwargs: [])

    result = explain_topic("Explain photosynthesis", "secondary school")

    assert result == {
        "explanation": INSUFFICIENT_CONTEXT_RESPONSE,
        "sources": [],
        "profile": "secondary school",
    }


def test_empty_explanation_request_rejected():
    with pytest.raises(RAGError, match="Explanation request cannot be empty"):
        explain_topic("   ", "secondary school")


def test_secondary_school_prompt_style():
    prompt = build_grounded_qa_prompt(
        "What is a variable?",
        [{"text": "A variable stores a value.", "metadata": {"chunk_index": 0}}],
        "secondary school",
    )

    assert "Answer only from the provided document context" in prompt
    assert "simple words" in prompt
    assert "everyday examples" in prompt
    assert "A variable stores a value." in prompt


def test_secondary_school_explanation_prompt_style():
    prompt = build_explanation_prompt(
        "Explain photosynthesis",
        [{"text": "Plants use light to make sugar.", "metadata": {"chunk_index": 0}}],
        "secondary school",
    )

    assert "Simple answer" in prompt
    assert "under 300 words" in prompt
    assert "Step-by-step explanation" in prompt
    assert "Everyday example" in prompt
    assert "Difficult words" in prompt
    assert "Remember this" in prompt
    assert "One small question" in prompt
    assert "short sentences" in prompt
    assert "Plants use light to make sugar." in prompt


def test_university_cs_prompt_style():
    prompt = build_grounded_qa_prompt(
        "What is Big O?",
        [{"text": "Big O describes algorithm growth.", "metadata": {"chunk_index": 0}}],
        "university CS",
    )

    assert "technical terms" in prompt
    assert "code examples" in prompt
    assert "Big O describes algorithm growth." in prompt


def test_university_cs_explanation_prompt_style():
    prompt = build_explanation_prompt(
        "Explain binary search",
        [{"text": "Binary search halves a sorted array.", "metadata": {"chunk_index": 0}}],
        "university CS",
    )

    assert "Precise definition" in prompt
    assert "under 450 words" in prompt
    assert "concise bullets" in prompt
    assert "Core idea" in prompt
    assert "Technical example" in prompt
    assert "Complexity/trade-off" in prompt
    assert "Edge case/common mistake" in prompt
    assert "Practice question" in prompt
    assert "pseudocode" in prompt
    assert "Binary search halves a sorted array." in prompt


def test_successful_grounded_answer_result_includes_answer_and_sources(monkeypatch):
    chunks = [
        {
            "text": "Stacks use last-in, first-out ordering.",
            "metadata": {"document_id": 1, "chunk_index": 0},
            "distance": 0.1,
        }
    ]
    captured = {}

    monkeypatch.setattr(rag, "embed_query", lambda question: [0.2, 0.8])
    monkeypatch.setattr(rag, "search_chunks", lambda embedding, top_k, **kwargs: chunks)

    def fake_generate_response(prompt):
        captured["prompt"] = prompt
        return "A stack removes the most recently added item first."

    monkeypatch.setattr(rag, "generate_response", fake_generate_response)

    result = answer_question(
        "How does a stack work?",
        "university CS",
        top_k=1,
        response_language="fr",
    )

    assert result["answer"] == "A stack removes the most recently added item first."
    assert result["sources"] == chunks
    assert result["profile"] == "university CS"
    assert result["language"] == "fr"
    assert "Answer in French." in captured["prompt"]
    assert "Stacks use last-in, first-out ordering." in captured["prompt"]


def test_successful_explanation_result_includes_explanation_and_sources(monkeypatch):
    chunks = [
        {
            "text": "Binary search halves the search interval each step.",
            "metadata": {"document_id": 1, "chunk_index": 0},
            "distance": 0.1,
        }
    ]
    captured = {}

    monkeypatch.setattr(rag, "embed_query", lambda topic: [0.3, 0.7])
    monkeypatch.setattr(rag, "search_chunks", lambda embedding, top_k, **kwargs: chunks)

    def fake_generate_response(prompt):
        captured["prompt"] = prompt
        return "Binary search is O(log n) because each step halves the interval."

    monkeypatch.setattr(rag, "generate_response", fake_generate_response)

    result = explain_topic(
        "Explain binary search",
        "university CS",
        top_k=1,
        response_language="en",
        document_id=12,
    )

    assert result["explanation"] == (
        "Binary search is O(log n) because each step halves the interval."
    )
    assert result["sources"] == chunks
    assert result["profile"] == "university CS"
    assert result["language"] == "en"
    assert result["document_id"] == 12
    assert "Write the explanation in English." in captured["prompt"]
    assert "Binary search halves the search interval each step." in captured["prompt"]
