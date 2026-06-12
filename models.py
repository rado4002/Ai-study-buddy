"""Shared data models."""

from dataclasses import dataclass


@dataclass
class StudentProfile:
    id: int | None
    name: str
    description: str = ""


@dataclass
class Subject:
    id: int | None
    name: str
    created_at: str | None = None


@dataclass
class Document:
    id: int | None
    subject_id: int
    file_name: str
    file_type: str
    storage_path: str
    chunk_count: int = 0
    processing_status: str = "created"
    retrieval_ready: bool = False
    error_message: str | None = None
    created_at: str | None = None


@dataclass
class StudySession:
    id: int | None
    document_id: int
    profile_id: int
    mode: str
    created_at: str | None = None


@dataclass
class QuizResult:
    id: int | None
    document_id: int
    profile_id: int
    question: str
    expected_answer: str
    student_answer: str
    score: float
    topic: str
    feedback: str
    created_at: str | None = None


@dataclass
class WeakTopic:
    id: int | None
    document_id: int
    profile_id: int
    topic: str
    mistake_count: int
    last_seen_at: str | None = None
