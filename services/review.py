"""Deterministic review summaries from quiz history."""

from pathlib import Path
import sqlite3
from typing import Any

from repositories.quiz_repository import list_quiz_results, list_weak_topics


def _revision_actions(weak_topics) -> list[str]:
    if not weak_topics:
        return ["Take a quiz to identify weak topics."]
    return [
        f"Review {topic.topic} and retry related questions."
        for topic in weak_topics
    ]


def generate_review_summary(
    document_id: int | None = None,
    profile_id: int | None = None,
    subject_id: int | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Return review metrics and weak topic recommendations."""
    results = list_quiz_results(
        document_id=document_id,
        profile_id=profile_id,
        subject_id=subject_id,
        conn=conn,
        db_path=db_path,
    )
    weak_topics = list_weak_topics(
        document_id=document_id,
        profile_id=profile_id,
        conn=conn,
        db_path=db_path,
    )

    total = len(results)
    correct = sum(1 for result in results if result.score >= 1.0)
    incorrect = total - correct
    accuracy = round((correct / total) * 100, 2) if total else 0.0

    return {
        "total_answered": total,
        "correct_count": correct,
        "incorrect_count": incorrect,
        "accuracy_percentage": accuracy,
        "weak_topics": weak_topics,
        "recommended_revision_actions": _revision_actions(weak_topics),
    }
