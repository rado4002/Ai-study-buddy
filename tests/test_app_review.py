from types import SimpleNamespace

import app
from models import QuizResult


def _profile():
    return SimpleNamespace(id=5, name="University CS")


def _document_result():
    return {
        "document_id": 9,
        "chunks": [
            {
                "text": "Binary search needs sorted input.",
                "metadata": {"file_name": "binary.txt", "chunk_index": 0},
            }
        ],
    }


def _quiz_result():
    return QuizResult(
        id=1,
        document_id=9,
        profile_id=5,
        question="Why does binary search need sorted input?",
        expected_answer="Sorted input lets it discard half safely.",
        student_answer="It is faster.",
        score=0.0,
        topic="Binary Search",
        feedback='{"status": "incorrect"}',
    )


def test_build_weak_review_payload_handles_no_saved_results(monkeypatch):
    monkeypatch.setattr(app, "get_quiz_results_by_document_and_profile", lambda **kwargs: [])

    payload = app.build_weak_review_payload(_profile(), _document_result())

    assert payload["quiz_results"] == []
    assert payload["weak_topics"] == []
    assert payload["focused_review"] == []
    assert payload["mini_quiz"]["questions"] == []


def test_build_weak_review_payload_uses_saved_results_and_backend(monkeypatch):
    result = _quiz_result()
    weak_topics = [{"topic": "Binary Search", "repeated_mistakes": 1}]
    review = [{"topic_name": "Binary Search"}]
    mini_quiz = {"questions": [{"question": "Targeted question?"}]}
    calls = {}

    monkeypatch.setattr(
        app,
        "get_quiz_results_by_document_and_profile",
        lambda **kwargs: [result],
    )
    monkeypatch.setattr(app, "detect_weak_topics", lambda results: weak_topics)

    def fake_persist(summaries, document_id, profile_id):
        calls["persist"] = (summaries, document_id, profile_id)

    monkeypatch.setattr(app, "persist_weak_topic_summaries", fake_persist)
    monkeypatch.setattr(
        app,
        "generate_focused_review_content",
        lambda **kwargs: review,
    )
    monkeypatch.setattr(
        app,
        "generate_weak_topic_mini_quiz",
        lambda **kwargs: mini_quiz,
    )

    payload = app.build_weak_review_payload(_profile(), _document_result())

    assert payload["quiz_results"] == [result]
    assert payload["weak_topics"] == weak_topics
    assert payload["focused_review"] == review
    assert payload["mini_quiz"] == mini_quiz
    assert calls["persist"] == (weak_topics, 9, 5)
