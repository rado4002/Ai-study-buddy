"""Evaluate the baseline similarity evaluator against the prototype dataset."""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.models import AnswerEvaluationInput, EvaluationLabel
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator
from training.answer_evaluation.validate_dataset import validate_dataset_file


PROTOTYPE_DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "prototype_cs_short_answer_dataset.csv"
)

BASELINE_LABELS = [
    EvaluationLabel.CORRECT.value,
    EvaluationLabel.PARTIALLY_CORRECT.value,
    EvaluationLabel.MISSING_KEY_CONCEPT.value,
    EvaluationLabel.MISCONCEPTION.value,
    EvaluationLabel.INCORRECT.value,
    EvaluationLabel.OFF_TOPIC.value,
]


def calculate_accuracy(y_true: list[str], y_pred: list[str]) -> float:
    """Return exact-label accuracy."""
    if not y_true:
        return 0.0
    correct = sum(1 for expected, predicted in zip(y_true, y_pred) if expected == predicted)
    return correct / len(y_true)


def calculate_confusion_matrix(
    y_true: list[str],
    y_pred: list[str],
    labels: list[str],
) -> dict[str, dict[str, int]]:
    """Return a nested confusion matrix as expected -> predicted counts."""
    matrix = {expected: {predicted: 0 for predicted in labels} for expected in labels}
    for expected, predicted in zip(y_true, y_pred):
        if expected not in matrix:
            continue
        if predicted not in matrix[expected]:
            matrix[expected][predicted] = 0
        matrix[expected][predicted] += 1
    return matrix


def calculate_per_label_metrics(
    y_true: list[str],
    y_pred: list[str],
    labels: list[str],
) -> dict[str, dict[str, float]]:
    """Return precision, recall, and F1 for each label."""
    metrics: dict[str, dict[str, float]] = {}
    for label in labels:
        true_positive = sum(
            1 for expected, predicted in zip(y_true, y_pred) if expected == label and predicted == label
        )
        false_positive = sum(
            1 for expected, predicted in zip(y_true, y_pred) if expected != label and predicted == label
        )
        false_negative = sum(
            1 for expected, predicted in zip(y_true, y_pred) if expected == label and predicted != label
        )
        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive > 0
            else 0.0
        )
        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative > 0
            else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall > 0
            else 0.0
        )
        metrics[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    return metrics


def load_dataset(path: str | Path = PROTOTYPE_DATASET_PATH) -> list[dict[str, str]]:
    """Load a validated CSV dataset."""
    dataset_path = Path(path)
    validation_errors = validate_dataset_file(dataset_path)
    if validation_errors:
        message = "\n".join(f"- {error}" for error in validation_errors)
        raise ValueError(f"Dataset validation failed:\n{message}")

    with dataset_path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def evaluate_rows(rows: list[dict[str, str]]) -> dict:
    """Evaluate rows with the default SimilarityAnswerEvaluator."""
    evaluator = SimilarityAnswerEvaluator()
    y_true: list[str] = []
    y_pred: list[str] = []

    for row in rows:
        input_data = AnswerEvaluationInput(
            question=row["question"],
            reference_answer=row["reference_answer"],
            student_answer=row["student_answer"],
            subject=row.get("subject"),
            topic=row.get("topic"),
            difficulty=row.get("difficulty"),
            learning_level=row.get("learning_level"),
        )
        result = evaluator.evaluate(input_data)
        y_true.append(row["label"])
        y_pred.append(result.label.value)

    return {
        "total_examples": len(rows),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS),
        "confusion_matrix": calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS),
        "y_true": y_true,
        "y_pred": y_pred,
    }


def format_metrics_report(dataset_path: Path, metrics: dict) -> str:
    """Return a readable baseline metrics report."""
    lines = [
        "Answer Evaluation Baseline Report",
        f"Dataset: {dataset_path}",
        f"Total rows: {metrics['total_examples']}",
        f"Accuracy: {metrics['accuracy']:.3f}",
        "",
        "Per-label metrics:",
        "label,precision,recall,f1",
    ]
    for label in BASELINE_LABELS:
        label_metrics = metrics["per_label_metrics"][label]
        lines.append(
            f"{label},"
            f"{label_metrics['precision']:.3f},"
            f"{label_metrics['recall']:.3f},"
            f"{label_metrics['f1']:.3f}"
        )

    lines.extend(["", "Confusion matrix:", "expected\\predicted," + ",".join(BASELINE_LABELS)])
    matrix = metrics["confusion_matrix"]
    for expected in BASELINE_LABELS:
        counts = ",".join(str(matrix[expected].get(predicted, 0)) for predicted in BASELINE_LABELS)
        lines.append(f"{expected},{counts}")

    lines.extend(
        [
            "",
            "Note: This is a lexical similarity baseline, not the final model.",
            "Similarity baselines may work for close or correct answers.",
            "They may struggle with missing key concepts and misconceptions.",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    dataset_path = PROTOTYPE_DATASET_PATH
    try:
        rows = load_dataset(dataset_path)
    except ValueError as exc:
        print(str(exc))
        return 1

    metrics = evaluate_rows(rows)
    print(format_metrics_report(dataset_path, metrics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

