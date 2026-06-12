from database import get_connection, initialize_database
from models import Document
from repositories.document_repository import (
    create_document,
    get_document,
    list_documents,
    update_document_chunk_count,
    update_document_processing_state,
)


def _create_subject(conn) -> int:
    cursor = conn.execute("INSERT INTO subjects (name) VALUES (?)", ("Math",))
    return int(cursor.lastrowid)


def test_document_repository_create_get_list_and_update(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        subject_id = _create_subject(conn)
        document_id = create_document(
            Document(
                id=None,
                subject_id=subject_id,
                file_name="lesson.txt",
                file_type="txt",
                storage_path="data/uploads/lesson.txt",
            ),
            conn=conn,
        )
        update_document_chunk_count(document_id, 4, conn=conn)

        document = get_document(document_id, conn=conn)
        documents = list_documents(subject_id=subject_id, conn=conn)

    assert document is not None
    assert document.id == document_id
    assert document.file_name == "lesson.txt"
    assert document.chunk_count == 4
    assert document.processing_status == "created"
    assert document.retrieval_ready is False
    assert [item.id for item in documents] == [document_id]


def test_document_repository_can_use_db_path(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        subject_id = _create_subject(conn)

    document_id = create_document(
        Document(
            id=None,
            subject_id=subject_id,
            file_name="lesson.pdf",
            file_type="pdf",
            storage_path="data/uploads/lesson.pdf",
        ),
        db_path=db_path,
    )

    assert get_document(document_id, db_path=db_path).file_type == "pdf"


def test_document_processing_state_update(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        subject_id = _create_subject(conn)
        document_id = create_document(
            Document(
                id=None,
                subject_id=subject_id,
                file_name="lesson.txt",
                file_type="txt",
                storage_path="data/uploads/lesson.txt",
            ),
            conn=conn,
        )
        update_document_processing_state(
            document_id,
            "retrieval_ready",
            retrieval_ready=True,
            conn=conn,
        )
        document = get_document(document_id, conn=conn)

    assert document.processing_status == "retrieval_ready"
    assert document.retrieval_ready is True
    assert document.error_message is None


def test_failed_document_processing_state_update(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        subject_id = _create_subject(conn)
        document_id = create_document(
            Document(
                id=None,
                subject_id=subject_id,
                file_name="lesson.txt",
                file_type="txt",
                storage_path="data/uploads/lesson.txt",
            ),
            conn=conn,
        )
        update_document_processing_state(
            document_id,
            "failed",
            retrieval_ready=False,
            error_message="Embedding failed",
            conn=conn,
        )
        document = get_document(document_id, conn=conn)

    assert document.processing_status == "failed"
    assert document.retrieval_ready is False
    assert document.error_message == "Embedding failed"
