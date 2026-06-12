"""Subject repository functions."""

import sqlite3

from models import Subject


def _row_to_subject(row: sqlite3.Row) -> Subject:
    return Subject(
        id=row["id"],
        name=row["name"],
        created_at=row["created_at"],
    )


def create_subject(conn: sqlite3.Connection, subject: Subject) -> int:
    """Create a subject and return its id."""
    cursor = conn.execute(
        "INSERT INTO subjects (name) VALUES (?)",
        (subject.name.strip(),),
    )
    return int(cursor.lastrowid)


def get_subject(conn: sqlite3.Connection, subject_id: int) -> Subject | None:
    """Fetch a subject by id."""
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM subjects WHERE id = ?",
        (subject_id,),
    ).fetchone()
    return _row_to_subject(row) if row else None


def list_subjects(conn: sqlite3.Connection) -> list[Subject]:
    """List subjects."""
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM subjects ORDER BY name COLLATE NOCASE").fetchall()
    return [_row_to_subject(row) for row in rows]
