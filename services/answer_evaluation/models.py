"""Domain models for student answer evaluation."""

from dataclasses import dataclass, field
from enum import Enum


class EvaluationLabel(str, Enum):
    """Supported labels for answer evaluation outcomes."""

    CORRECT = "CORRECT"
    PARTIALLY_CORRECT = "PARTIALLY_CORRECT"
    MISSING_KEY_CONCEPT = "MISSING_KEY_CONCEPT"
    MISCONCEPTION = "MISCONCEPTION"
    OFF_TOPIC = "OFF_TOPIC"
    INCORRECT = "INCORRECT"


class ConfidenceLevel(str, Enum):
    """Confidence bands for an evaluation result."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class EvaluatorType(str, Enum):
    """Evaluator implementations supported by the contract."""

    PLACEHOLDER = "PLACEHOLDER"
    BASELINE_SIMILARITY = "BASELINE_SIMILARITY"
    TRAINED_CLASSIFIER = "TRAINED_CLASSIFIER"
    HYBRID = "HYBRID"


def _validate_required_text(value: str, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must not be empty.")


def _validate_unit_interval(value: float, field_name: str) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{field_name} must be between 0.0 and 1.0.")


@dataclass
class AnswerEvaluationInput:
    """Input required to evaluate a student answer."""

    question: str
    reference_answer: str
    student_answer: str
    subject: str | None = None
    topic: str | None = None
    difficulty: str | None = None
    learning_level: str | None = None

    def __post_init__(self) -> None:
        _validate_required_text(self.question, "question")
        _validate_required_text(self.reference_answer, "reference_answer")
        _validate_required_text(self.student_answer, "student_answer")


@dataclass
class EvaluationResult:
    """Result returned by any answer evaluator implementation."""

    label: EvaluationLabel
    score: float
    confidence: ConfidenceLevel
    diagnosis: str
    feedback: str
    evaluator_type: EvaluatorType
    similarity: float | None = None
    missing_concepts: list[str] = field(default_factory=list)
    misconception_detected: bool = False

    def __post_init__(self) -> None:
        _validate_unit_interval(self.score, "score")
        if self.similarity is not None:
            _validate_unit_interval(self.similarity, "similarity")
