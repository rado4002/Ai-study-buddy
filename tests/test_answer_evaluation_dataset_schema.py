from pathlib import Path
import csv
from collections import Counter

from training.answer_evaluation.dataset_schema import DATASET_FIELDS, REQUIRED_FIELDS
from training.answer_evaluation.validate_dataset import validate_dataset_file, validate_dataset_row


def _valid_row() -> dict:
    return {
        "id": "cs-001",
        "subject": "Computer Science",
        "topic": "Stacks",
        "difficulty": "beginner",
        "learning_level": "university_cs",
        "question": "What order does a stack follow?",
        "reference_answer": "A stack follows last-in first-out order.",
        "student_answer": "A stack follows last-in first-out order.",
        "label": "CORRECT",
        "score": "1.0",
        "key_concepts": "LIFO; stack",
        "missing_concepts": "",
        "misconception_detected": "false",
        "feedback_hint": "Good answer. The main idea is present.",
        "source_document": "cs_notes.txt",
        "source_page": "1",
        "source_type": "txt",
        "notes": "Correct example.",
    }


def test_dataset_schema_includes_required_and_optional_fields():
    for field in REQUIRED_FIELDS:
        assert field in DATASET_FIELDS
    assert "notes" in DATASET_FIELDS


def test_valid_row_passes():
    assert validate_dataset_row(_valid_row()) == []


def test_empty_question_fails():
    row = _valid_row()
    row["question"] = "   "

    assert "Field must not be empty: question" in validate_dataset_row(row)


def test_invalid_label_fails():
    row = _valid_row()
    row["label"] = "MOSTLY_RIGHT"

    assert "Invalid label: MOSTLY_RIGHT" in validate_dataset_row(row)


def test_score_below_zero_fails():
    row = _valid_row()
    row["score"] = "-0.1"

    assert "Score must be between 0.0 and 1.0" in validate_dataset_row(row)


def test_score_above_one_fails():
    row = _valid_row()
    row["score"] = "1.1"

    assert "Score must be between 0.0 and 1.0" in validate_dataset_row(row)


def test_invalid_misconception_detected_fails():
    row = _valid_row()
    row["misconception_detected"] = "maybe"

    assert "misconception_detected must be true or false" in validate_dataset_row(row)


def test_missing_required_field_fails():
    row = _valid_row()
    row.pop("reference_answer")

    assert "Missing required field: reference_answer" in validate_dataset_row(row)


def test_invalid_difficulty_fails():
    row = _valid_row()
    row["difficulty"] = "expert"

    assert "Invalid difficulty: expert" in validate_dataset_row(row)


def test_invalid_learning_level_fails():
    row = _valid_row()
    row["learning_level"] = "middle_school"

    assert "Invalid learning_level: middle_school" in validate_dataset_row(row)


def test_valid_sample_csv_passes():
    sample_path = Path("training/answer_evaluation/datasets/sample_cs_short_answer_dataset.csv")

    assert validate_dataset_file(sample_path) == []


def test_prototype_csv_passes_and_is_balanced():
    prototype_path = Path("training/answer_evaluation/datasets/prototype_cs_short_answer_dataset.csv")

    assert validate_dataset_file(prototype_path) == []

    with prototype_path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    label_counts = Counter(row["label"] for row in rows)
    topics = {row["topic"] for row in rows}

    assert len(rows) == 48
    assert topics == {
        "Stack",
        "Queue",
        "Recursion",
        "Function",
        "Loop",
        "Class/Object",
        "Binary Search",
        "Primary Key",
    }
    assert label_counts == {
        "CORRECT": 8,
        "PARTIALLY_CORRECT": 8,
        "MISSING_KEY_CONCEPT": 8,
        "MISCONCEPTION": 8,
        "INCORRECT": 8,
        "OFF_TOPIC": 8,
    }


def test_v1_csv_passes_and_is_balanced():
    dataset_path = Path("training/answer_evaluation/datasets/cs_short_answer_dataset_v1.csv")

    assert validate_dataset_file(dataset_path) == []

    with dataset_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    label_counts = Counter(row["label"] for row in rows)
    topics = {row["topic"] for row in rows}

    assert reader.fieldnames == REQUIRED_FIELDS
    assert len(rows) == 186
    assert topics == {
        "Stack",
        "Queue",
        "Recursion",
        "Function",
        "Loop",
        "Class/Object",
        "Binary Search",
        "Primary Key",
        "Array",
        "Linked List",
        "Tree",
        "Graph",
        "Sorting",
        "Inheritance",
        "Encapsulation",
        "Variable",
        "Algorithm",
        "Database Table",
        "Foreign Key",
        "Supervised Learning",
    }
    assert label_counts == {
        "CORRECT": 31,
        "PARTIALLY_CORRECT": 31,
        "MISSING_KEY_CONCEPT": 31,
        "MISCONCEPTION": 31,
        "INCORRECT": 31,
        "OFF_TOPIC": 31,
    }


def test_v2_csv_passes_and_is_balanced():
    dataset_path = Path("training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv")

    assert validate_dataset_file(dataset_path) == []

    with dataset_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    label_counts = Counter(row["label"] for row in rows)
    topics = {row["topic"] for row in rows}

    assert reader.fieldnames == REQUIRED_FIELDS
    assert len(rows) == 240
    assert "Embedding" in topics
    assert label_counts == {
        "CORRECT": 40,
        "PARTIALLY_CORRECT": 40,
        "MISSING_KEY_CONCEPT": 40,
        "MISCONCEPTION": 40,
        "INCORRECT": 40,
        "OFF_TOPIC": 40,
    }
