"""Quiz result and weak topic repository functions."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from database import get_connection
from models import QuizResult, WeakTopic


@contextmanager
def _managed_connection(
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> Iterator[sqlite3.Connection]:
    if conn is not None:
        yield conn
        return

    connection = get_connection(db_path) if db_path is not None else get_connection()
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def _row_to_quiz_result(row: sqlite3.Row) -> QuizResult:
    return QuizResult(
        id=row["id"],
        document_id=row["document_id"],
        profile_id=row["profile_id"],
        question=row["question"],
        expected_answer=row["expected_answer"],
        student_answer=row["student_answer"],
        score=row["score"],
        topic=row["topic"],
        feedback=row["feedback"],
        created_at=row["created_at"],
    )


def _row_to_weak_topic(row: sqlite3.Row) -> WeakTopic:
    return WeakTopic(
        id=row["id"],
        document_id=row["document_id"],
        profile_id=row["profile_id"],
        topic=row["topic"],
        mistake_count=row["mistake_count"],
        last_seen_at=row["last_seen_at"],
    )


def save_quiz_result(
    result: QuizResult,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> int:
    """Persist a quiz result and return its id."""
    with _managed_connection(conn, db_path) as active_conn:
        cursor = active_conn.execute(
            """
            INSERT INTO quiz_results (
                document_id, profile_id, question, expected_answer,
                student_answer, score, topic, feedback
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.document_id,
                result.profile_id,
                result.question,
                result.expected_answer,
                result.student_answer,
                result.score,
                result.topic,
                result.feedback,
            ),
        )
        return int(cursor.lastrowid)


def list_quiz_results(
    document_id: int | None = None,
    profile_id: int | None = None,
    subject_id: int | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> list[QuizResult]:
    """List quiz results by document, profile, or subject."""
    query = "SELECT qr.* FROM quiz_results qr"
    clauses: list[str] = []
    params: list[int] = []

    if subject_id is not None:
        query += " JOIN documents d ON d.id = qr.document_id"
        clauses.append("d.subject_id = ?")
        params.append(subject_id)
    if document_id is not None:
        clauses.append("qr.document_id = ?")
        params.append(document_id)
    if profile_id is not None:
        clauses.append("qr.profile_id = ?")
        params.append(profile_id)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY qr.created_at DESC, qr.id DESC"

    with _managed_connection(conn, db_path) as active_conn:
        active_conn.row_factory = sqlite3.Row
        rows = active_conn.execute(query, tuple(params)).fetchall()
    return [_row_to_quiz_result(row) for row in rows]


def get_quiz_results_by_document_and_profile(
    document_id: int,
    profile_id: int,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> list[QuizResult]:
    """Return quiz results for one document/profile learning loop."""
    return list_quiz_results(
        document_id=document_id,
        profile_id=profile_id,
        conn=conn,
        db_path=db_path,
    )


def upsert_weak_topic(
    topic: WeakTopic,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> None:
    """Create or increment a weak topic."""
    with _managed_connection(conn, db_path) as active_conn:
        active_conn.execute(
            """
            INSERT INTO weak_topics (document_id, profile_id, topic, mistake_count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(document_id, profile_id, topic)
            DO UPDATE SET
                mistake_count = mistake_count + excluded.mistake_count,
                last_seen_at = CURRENT_TIMESTAMP
            """,
            (
                topic.document_id,
                topic.profile_id,
                topic.topic,
                topic.mistake_count,
            ),
        )


def update_weak_topic_from_incorrect_answer(
    result: QuizResult,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
    passing_score: float = 1.0,
) -> None:
    """Update weak topic count when a quiz result is incorrect."""
    if result.score >= passing_score or not result.topic.strip():
        return
    upsert_weak_topic(
        WeakTopic(
            id=None,
            document_id=result.document_id,
            profile_id=result.profile_id,
            topic=result.topic,
            mistake_count=1,
        ),
        conn=conn,
        db_path=db_path,
    )


def list_weak_topics(
    document_id: int | None = None,
    profile_id: int | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> list[WeakTopic]:
    """List weak topics by document and/or profile."""
    query = "SELECT * FROM weak_topics"
    clauses: list[str] = []
    params: list[int] = []
    if document_id is not None:
        clauses.append("document_id = ?")
        params.append(document_id)
    if profile_id is not None:
        clauses.append("profile_id = ?")
        params.append(profile_id)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY mistake_count DESC, last_seen_at DESC, id DESC"

    with _managed_connection(conn, db_path) as active_conn:
        active_conn.row_factory = sqlite3.Row
        rows = active_conn.execute(query, tuple(params)).fetchall()
    return [_row_to_weak_topic(row) for row in rows]


def persist_weak_topic_summaries(
    summaries: list[dict],
    document_id: int,
    profile_id: int,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> None:
    """Persist deterministic weak-topic counts from computed summaries."""
    with _managed_connection(conn, db_path) as active_conn:
        for summary in summaries:
            topic = str(summary.get("topic", "")).strip()
            if not topic:
                continue
            mistake_count = int(summary.get("repeated_mistakes", 0) or 0)
            if mistake_count <= 0:
                continue
            active_conn.execute(
                """
                INSERT INTO weak_topics (document_id, profile_id, topic, mistake_count)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(document_id, profile_id, topic)
                DO UPDATE SET
                    mistake_count = excluded.mistake_count,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (document_id, profile_id, topic, mistake_count),
            )
