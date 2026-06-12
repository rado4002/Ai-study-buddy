"""SQLite connection helpers."""

import sqlite3
from pathlib import Path

from config import SQLITE_PATH, create_required_directories


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {
        row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def get_connection(db_path: Path = SQLITE_PATH) -> sqlite3.Connection:
    """Return a SQLite connection for the local app database."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(db_path: Path = SQLITE_PATH) -> None:
    """Create the MVP SQLite schema if it does not exist."""
    create_required_directories()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS student_profiles (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY,
                subject_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT NOT NULL CHECK (file_type IN ('pdf', 'docx', 'txt')),
                storage_path TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0 CHECK (chunk_count >= 0),
                processing_status TEXT NOT NULL DEFAULT 'created',
                retrieval_ready INTEGER NOT NULL DEFAULT 0 CHECK (retrieval_ready IN (0, 1)),
                error_message TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY,
                document_id INTEGER NOT NULL,
                profile_id INTEGER NOT NULL,
                mode TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (profile_id) REFERENCES student_profiles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY,
                document_id INTEGER NOT NULL,
                profile_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                student_answer TEXT NOT NULL,
                score REAL NOT NULL CHECK (score >= 0.0 AND score <= 1.0),
                topic TEXT NOT NULL,
                feedback TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (profile_id) REFERENCES student_profiles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS weak_topics (
                id INTEGER PRIMARY KEY,
                document_id INTEGER NOT NULL,
                profile_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                mistake_count INTEGER NOT NULL DEFAULT 1 CHECK (mistake_count >= 0),
                last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (profile_id) REFERENCES student_profiles(id) ON DELETE CASCADE,
                UNIQUE (document_id, profile_id, topic)
            );

            CREATE INDEX IF NOT EXISTS idx_documents_subject_id
                ON documents(subject_id);
            CREATE INDEX IF NOT EXISTS idx_quiz_results_document_profile
                ON quiz_results(document_id, profile_id);
            CREATE INDEX IF NOT EXISTS idx_weak_topics_document_profile
                ON weak_topics(document_id, profile_id);
            """
        )
        _ensure_column(
            conn,
            "documents",
            "processing_status",
            "TEXT NOT NULL DEFAULT 'created'",
        )
        _ensure_column(
            conn,
            "documents",
            "retrieval_ready",
            "INTEGER NOT NULL DEFAULT 0 CHECK (retrieval_ready IN (0, 1))",
        )
        _ensure_column(conn, "documents", "error_message", "TEXT")
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_documents_retrieval_ready
            ON documents(retrieval_ready)
            """
        )
