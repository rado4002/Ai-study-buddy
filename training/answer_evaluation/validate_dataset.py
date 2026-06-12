"""Validation helpers for answer evaluation datasets."""

import csv
from pathlib import Path
from typing import Any

from training.answer_evaluation.dataset_schema import (
    DATASET_FIELDS,
    NON_EMPTY_FIELDS,
    REQUIRED_FIELDS,
    VALID_BOOLEAN_VALUES,
    VALID_DIFFICULTIES,
    VALID_LABELS,
    VALID_LEARNING_LEVELS,
)


def _clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def validate_dataset_row(row: dict) -> list[str]:
    """Return validation errors for one dataset row."""
    errors: list[str] = []

    for field in REQUIRED_FIELDS:
        if field not in row:
            errors.append(f"Missing required field: {field}")

    for field in NON_EMPTY_FIELDS:
        if field in row and not _clean(row.get(field)):
            errors.append(f"Field must not be empty: {field}")

    label = _clean(row.get("label"))
    if label and label not in VALID_LABELS:
        errors.append(f"Invalid label: {label}")

    score_text = _clean(row.get("score"))
    if score_text:
        try:
            score = float(score_text)
        except ValueError:
            errors.append(f"Invalid score: {score_text}")
        else:
            if not 0.0 <= score <= 1.0:
                errors.append("Score must be between 0.0 and 1.0")

    misconception = _clean(row.get("misconception_detected")).lower()
    if misconception and misconception not in VALID_BOOLEAN_VALUES:
        errors.append("misconception_detected must be true or false")

    difficulty = _clean(row.get("difficulty")).lower()
    if difficulty and difficulty not in VALID_DIFFICULTIES:
        errors.append(f"Invalid difficulty: {difficulty}")

    learning_level = _clean(row.get("learning_level")).lower()
    if learning_level and learning_level not in VALID_LEARNING_LEVELS:
        errors.append(f"Invalid learning_level: {learning_level}")

    return errors


def validate_dataset_file(path: str | Path) -> list[str]:
    """Return validation errors for a CSV dataset file."""
    dataset_path = Path(path)
    if not dataset_path.exists():
        return [f"Dataset file does not exist: {dataset_path}"]
    if dataset_path.suffix.lower() != ".csv":
        return [f"Dataset file must be a CSV file: {dataset_path}"]

    errors: list[str] = []
    try:
        with dataset_path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None:
                return ["Dataset file is empty or missing a header row"]

            missing_columns = [field for field in REQUIRED_FIELDS if field not in reader.fieldnames]
            for field in missing_columns:
                errors.append(f"Missing required column: {field}")

            unknown_columns = [field for field in reader.fieldnames if field not in DATASET_FIELDS]
            for field in unknown_columns:
                errors.append(f"Unknown column: {field}")

            for index, row in enumerate(reader, start=2):
                for row_error in validate_dataset_row(row):
                    errors.append(f"Row {index}: {row_error}")
    except OSError as exc:
        return [f"Could not read dataset file: {exc}"]

    return errors

