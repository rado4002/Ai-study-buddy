from database import get_connection, initialize_database
from models import Document, QuizResult
from repositories.document_repository import create_document
from repositories.quiz_repository import (
    save_quiz_result,
    update_weak_topic_from_incorrect_answer,
)
from services.review import generate_review_summary


def _seed_document(conn) -> tuple[int, int]:
    profile_id = conn.execute(
        "INSERT INTO student_profiles (name, description) VALUES (?, ?)",
        ("Secondary", "Simple"),
    ).lastrowid
    subject_id = conn.execute("INSERT INTO subjects (name) VALUES (?)", ("Math",)).lastrowid
    document_id = create_document(
        Document(
            id=None,
            subject_id=int(subject_id),
            file_name="fractions.txt",
            file_type="txt",
            storage_path="data/uploads/fractions.txt",
        ),
        conn=conn,
    )
    return int(profile_id), document_id


def _quiz_result(document_id: int, profile_id: int, score: float, topic: str) -> QuizResult:
    return QuizResult(
        id=None,
        document_id=document_id,
        profile_id=profile_id,
        question=f"What is {topic}?",
        expected_answer="Expected",
        student_answer="Student",
        score=score,
        topic=topic,
        feedback="Feedback",
    )


def test_review_summary_with_no_results(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    summary = generate_review_summary(db_path=db_path)

    assert summary["total_answered"] == 0
    assert summary["correct_count"] == 0
    assert summary["incorrect_count"] == 0
    assert summary["accuracy_percentage"] == 0.0
    assert summary["weak_topics"] == []
    assert summary["recommended_revision_actions"] == ["Take a quiz to identify weak topics."]


def test_review_summary_with_mixed_results(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, document_id = _seed_document(conn)
        correct = _quiz_result(document_id, profile_id, 1.0, "Fractions")
        incorrect = _quiz_result(document_id, profile_id, 0.0, "Equivalent Fractions")
        save_quiz_result(correct, conn=conn)
        save_quiz_result(incorrect, conn=conn)
        update_weak_topic_from_incorrect_answer(incorrect, conn=conn)
        summary = generate_review_summary(
            document_id=document_id,
            profile_id=profile_id,
            conn=conn,
        )

    assert summary["total_answered"] == 2
    assert summary["correct_count"] == 1
    assert summary["incorrect_count"] == 1
    assert summary["accuracy_percentage"] == 50.0
    assert summary["weak_topics"][0].topic == "Equivalent Fractions"
    assert summary["recommended_revision_actions"] == [
        "Review Equivalent Fractions and retry related questions."
    ]
