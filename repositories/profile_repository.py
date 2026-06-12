"""Student profile repository functions."""

import sqlite3

from models import StudentProfile


def _row_to_profile(row: sqlite3.Row) -> StudentProfile:
    return StudentProfile(
        id=row["id"],
        name=row["name"],
        description=row["description"],
    )


def create_profile(conn: sqlite3.Connection, profile: StudentProfile) -> int:
    """Create a profile if needed and return its id."""
    conn.execute(
        """
        INSERT OR IGNORE INTO student_profiles (name, description)
        VALUES (?, ?)
        """,
        (profile.name, profile.description),
    )
    row = conn.execute(
        "SELECT id FROM student_profiles WHERE name = ?",
        (profile.name,),
    ).fetchone()
    return int(row[0])


def get_profile(conn: sqlite3.Connection, profile_id: int) -> StudentProfile | None:
    """Fetch a profile by id."""
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM student_profiles WHERE id = ?",
        (profile_id,),
    ).fetchone()
    return _row_to_profile(row) if row else None


def get_profile_by_name(conn: sqlite3.Connection, name: str) -> StudentProfile | None:
    """Fetch a profile by canonical name."""
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM student_profiles WHERE name = ?",
        (name,),
    ).fetchone()
    return _row_to_profile(row) if row else None


def list_profiles(conn: sqlite3.Connection) -> list[StudentProfile]:
    """List available learner profiles."""
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM student_profiles ORDER BY id").fetchall()
    return [_row_to_profile(row) for row in rows]
