import sqlite3

from database import get_connection, initialize_database


EXPECTED_TABLES = {
    "student_profiles",
    "subjects",
    "documents",
    "study_sessions",
    "quiz_results",
    "weak_topics",
}


def test_initialize_database_creates_schema(tmp_path):
    db_path = tmp_path / "study_buddy.db"

    initialize_database(db_path)

    with get_connection(db_path) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        foreign_keys = conn.execute("PRAGMA foreign_keys").fetchone()[0]

    assert EXPECTED_TABLES.issubset(tables)
    assert foreign_keys == 1


def test_database_constraints_match_mvp_rules(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO student_profiles (name, description) VALUES (?, ?)",
            ("Secondary school", "Simple explanations"),
        )
        conn.execute("INSERT INTO subjects (name) VALUES (?)", ("Math",))
        subject_id = conn.execute("SELECT id FROM subjects").fetchone()[0]

        conn.execute(
            """
            INSERT INTO documents (subject_id, file_name, file_type, storage_path)
            VALUES (?, ?, ?, ?)
            """,
            (subject_id, "lesson.pdf", "pdf", "data/uploads/lesson.pdf"),
        )

        try:
            conn.execute(
                """
                INSERT INTO documents (subject_id, file_name, file_type, storage_path)
                VALUES (?, ?, ?, ?)
                """,
                (subject_id, "lesson.png", "png", "data/uploads/lesson.png"),
            )
        except sqlite3.IntegrityError:
            invalid_file_rejected = True
        else:
            invalid_file_rejected = False

    assert invalid_file_rejected


def test_documents_table_tracks_processing_state(tmp_path):
    db_path = tmp_path / "study_buddy.db"
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(documents)").fetchall()
        }

    assert {"processing_status", "retrieval_ready", "error_message"}.issubset(columns)
