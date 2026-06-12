"""Dataset schema for student answer evaluation experiments."""

from services.answer_evaluation.models import EvaluationLabel


REQUIRED_FIELDS = [
    "id",
    "subject",
    "topic",
    "difficulty",
    "learning_level",
    "question",
    "reference_answer",
    "student_answer",
    "label",
    "score",
    "key_concepts",
    "missing_concepts",
    "misconception_detected",
    "feedback_hint",
]

OPTIONAL_FIELDS = [
    "source_document",
    "source_page",
    "source_type",
    "notes",
]

DATASET_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

VALID_LABELS = {label.value for label in EvaluationLabel}
VALID_DIFFICULTIES = {"beginner", "intermediate", "advanced"}
VALID_LEARNING_LEVELS = {"secondary", "beginner", "university_cs", "advanced"}
VALID_BOOLEAN_VALUES = {"true", "false"}

NON_EMPTY_FIELDS = [
    "id",
    "subject",
    "topic",
    "difficulty",
    "learning_level",
    "question",
    "reference_answer",
    "student_answer",
    "label",
    "score",
    "misconception_detected",
    "feedback_hint",
]

