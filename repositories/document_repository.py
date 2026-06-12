"""Document repository functions."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from database import get_connection
from models import Document


@contextmanager
def _managed_connection(
    conn: sqlite3.Connection | None = None, db_path: Path | None = None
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


def _row_to_document(row: sqlite3.Row) -> Document:
    return Document(
        id=row["id"],
        subject_id=row["subject_id"],
        file_name=row["file_name"],
        file_type=row["file_type"],
        storage_path=row["storage_path"],
        chunk_count=row["chunk_count"],
        processing_status=row["processing_status"],
        retrieval_ready=bool(row["retrieval_ready"]),
        error_message=row["error_message"],
        created_at=row["created_at"],
    )


def create_document(
    document: Document,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> int:
    """Insert a document record and return its id."""
    with _managed_connection(conn, db_path) as active_conn:
        cursor = active_conn.execute(
            """
            INSERT INTO documents (
                subject_id, file_name, file_type, storage_path, chunk_count,
                processing_status, retrieval_ready, error_message
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                document.subject_id,
                document.file_name,
                document.file_type,
                document.storage_path,
                document.chunk_count,
                document.processing_status,
                int(document.retrieval_ready),
                document.error_message,
            ),
        )
        return int(cursor.lastrowid)


def get_document(
    document_id: int,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> Document | None:
    """Fetch a document by id."""
    with _managed_connection(conn, db_path) as active_conn:
        active_conn.row_factory = sqlite3.Row
        row = active_conn.execute(
            "SELECT * FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
    return _row_to_document(row) if row else None


def list_documents(
    subject_id: int | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> list[Document]:
    """List documents, optionally filtered by subject."""
    query = "SELECT * FROM documents"
    params: tuple[int, ...] = ()
    if subject_id is not None:
        query += " WHERE subject_id = ?"
        params = (subject_id,)
    query += " ORDER BY created_at DESC, id DESC"

    with _managed_connection(conn, db_path) as active_conn:
        active_conn.row_factory = sqlite3.Row
        rows = active_conn.execute(query, params).fetchall()
    return [_row_to_document(row) for row in rows]


def update_document_chunk_count(
    document_id: int,
    chunk_count: int,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> None:
    """Update chunk count after chunking."""
    with _managed_connection(conn, db_path) as active_conn:
        active_conn.execute(
            "UPDATE documents SET chunk_count = ? WHERE id = ?",
            (chunk_count, document_id),
        )


def update_document_processing_state(
    document_id: int,
    processing_status: str,
    retrieval_ready: bool = False,
    error_message: str | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: Path | None = None,
) -> None:
    """Update document processing state and retrieval readiness."""
    with _managed_connection(conn, db_path) as active_conn:
        active_conn.execute(
            """
            UPDATE documents
            SET processing_status = ?, retrieval_ready = ?, error_message = ?
            WHERE id = ?
            """,
            (processing_status, int(retrieval_ready), error_message, document_id),
        )
