from models import Document, QuizResult, StudentProfile, StudySession, Subject, WeakTopic


def test_dataclasses_accept_unpersisted_records():
    profile = StudentProfile(id=None, name="Secondary school")
    subject = Subject(id=None, name="Mathematics")
    document = Document(
        id=None,
        subject_id=1,
        file_name="lesson.pdf",
        file_type="pdf",
        storage_path="data/uploads/lesson.pdf",
    )
    session = StudySession(id=None, document_id=1, profile_id=1, mode="qa")
    result = QuizResult(
        id=None,
        document_id=1,
        profile_id=1,
        question="What is a variable?",
        expected_answer="A named value.",
        student_answer="A value name.",
        score=0.8,
        topic="Variables",
        feedback="Mostly correct.",
    )
    weak_topic = WeakTopic(
        id=None,
        document_id=1,
        profile_id=1,
        topic="Variables",
        mistake_count=1,
    )

    assert profile.id is None
    assert subject.created_at is None
    assert document.chunk_count == 0
    assert session.mode == "qa"
    assert result.score == 0.8
    assert weak_topic.last_seen_at is None
