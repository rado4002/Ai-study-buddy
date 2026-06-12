from database import get_connection, initialize_database
from models import Document, QuizResult
from repositories.document_repository import create_document
from repositories.quiz_repository import (
    get_quiz_results_by_document_and_profile,
    list_quiz_results,
    list_weak_topics,
    persist_weak_topic_summaries,
    save_quiz_result,
    update_weak_topic_from_incorrect_answer,
)


def _seed_document(conn) -> tuple[int, int, int]:
    profile_id = conn.execute(
        "INSERT INTO student_profiles (name, description) VALUES (?, ?)",
        ("University CS", "Technical"),
    ).lastrowid
    subject_id = conn.execute("INSERT INTO subjects (name) VALUES (?)", ("CS",)).lastrowid
    document_id = create_document(
        Document(
            id=None,
            subject_id=subject_id,
            file_name="stack.txt",
            file_type="txt",
            storage_path="data/uploads/stack.txt",
        ),
        conn=conn,
    )
    return int(profile_id), int(subject_id), document_id


def _result(document_id: int, profile_id: int, score: float = 0.0) -> QuizResult:
    return QuizResult(
        id=None,
        document_id=document_id,
        profile_id=profile_id,
        question="How does a stack work?",
        expected_answer="LIFO",
        student_answer="FIFO",
        score=score,
        topic="Stacks",
        feedback="Review LIFO ordering.",
    )


def test_save_and_list_quiz_results(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, subject_id, document_id = _seed_document(conn)
        result_id = save_quiz_result(_result(document_id, profile_id), conn=conn)
        by_document = list_quiz_results(document_id=document_id, conn=conn)
        by_subject = list_quiz_results(subject_id=subject_id, conn=conn)

    assert result_id is not None
    assert len(by_document) == 1
    assert by_document[0].topic == "Stacks"
    assert [result.id for result in by_subject] == [result_id]


def test_save_quiz_result_can_store_correction_status_feedback(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, _, document_id = _seed_document(conn)
        result = _result(document_id, profile_id, score=0.5)
        result.feedback = '{"status": "partial", "recommended_next_step": "Trace one example."}'
        save_quiz_result(result, conn=conn)
        saved = list_quiz_results(document_id=document_id, profile_id=profile_id, conn=conn)

    assert saved[0].score == 0.5
    assert '"status": "partial"' in saved[0].feedback


def test_get_quiz_results_by_document_and_profile_filters_scope(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, _, document_id = _seed_document(conn)
        other_profile_id = conn.execute(
            "INSERT INTO student_profiles (name, description) VALUES (?, ?)",
            ("Secondary", "Simple"),
        ).lastrowid
        save_quiz_result(_result(document_id, profile_id), conn=conn)
        save_quiz_result(_result(document_id, int(other_profile_id)), conn=conn)
        scoped = get_quiz_results_by_document_and_profile(
            document_id=document_id,
            profile_id=profile_id,
            conn=conn,
        )

    assert len(scoped) == 1
    assert scoped[0].profile_id == profile_id


def test_weak_topic_creation_and_increment(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, _, document_id = _seed_document(conn)
        update_weak_topic_from_incorrect_answer(_result(document_id, profile_id), conn=conn)
        update_weak_topic_from_incorrect_answer(_result(document_id, profile_id), conn=conn)
        topics = list_weak_topics(document_id=document_id, profile_id=profile_id, conn=conn)

    assert len(topics) == 1
    assert topics[0].topic == "Stacks"
    assert topics[0].mistake_count == 2


def test_correct_answer_does_not_create_weak_topic(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, _, document_id = _seed_document(conn)
        update_weak_topic_from_incorrect_answer(
            _result(document_id, profile_id, score=1.0),
            conn=conn,
        )
        topics = list_weak_topics(document_id=document_id, profile_id=profile_id, conn=conn)

    assert topics == []


def test_persist_weak_topic_summaries_sets_computed_counts(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        profile_id, _, document_id = _seed_document(conn)
        persist_weak_topic_summaries(
            [{"topic": "Stacks", "repeated_mistakes": 3}],
            document_id=document_id,
            profile_id=profile_id,
            conn=conn,
        )
        persist_weak_topic_summaries(
            [{"topic": "Stacks", "repeated_mistakes": 1}],
            document_id=document_id,
            profile_id=profile_id,
            conn=conn,
        )
        topics = list_weak_topics(document_id=document_id, profile_id=profile_id, conn=conn)

    assert len(topics) == 1
    assert topics[0].mistake_count == 1
