"""Compare lexical and semantic answer-evaluation baselines."""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.models import AnswerEvaluationInput
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator
from training.answer_evaluation.evaluate_baseline import (
    BASELINE_LABELS,
    PROTOTYPE_DATASET_PATH,
    calculate_accuracy,
    calculate_confusion_matrix,
    calculate_per_label_metrics,
    load_dataset,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Compare lexical and semantic answer evaluation baselines.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=PROTOTYPE_DATASET_PATH,
        help="Path to the answer evaluation CSV dataset.",
    )
    return parser.parse_args(argv)


def evaluate_rows_with_evaluator(
    rows: list[dict[str, str]],
    evaluator: SimilarityAnswerEvaluator,
) -> dict:
    """Evaluate rows with the provided evaluator."""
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


def semantic_model_available(evaluator: SimilarityAnswerEvaluator | None = None) -> bool:
    """Return whether semantic similarity can run locally."""
    semantic_evaluator = evaluator or SimilarityAnswerEvaluator(use_semantic_model=True)
    return semantic_evaluator._calculate_semantic_similarity("same idea", "same idea") is not None


def compare_baselines(rows: list[dict[str, str]]) -> dict:
    """Return lexical metrics and semantic metrics when available."""
    lexical_metrics = evaluate_rows_with_evaluator(
        rows,
        SimilarityAnswerEvaluator(use_semantic_model=False),
    )

    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if not semantic_model_available(semantic_evaluator):
        return {
            "lexical": lexical_metrics,
            "semantic": None,
            "semantic_available": False,
            "semantic_error": "Semantic model could not load or generate embeddings locally.",
        }

    semantic_metrics = evaluate_rows_with_evaluator(rows, semantic_evaluator)
    return {
        "lexical": lexical_metrics,
        "semantic": semantic_metrics,
        "semantic_available": True,
        "semantic_error": None,
    }


def _format_per_label_f1_comparison(comparison: dict) -> list[str]:
    lines = ["Per-label F1 comparison:", "label,lexical_f1,semantic_f1"]
    lexical = comparison["lexical"]["per_label_metrics"]
    semantic = comparison.get("semantic")

    for label in BASELINE_LABELS:
        lexical_f1 = lexical[label]["f1"]
        semantic_f1 = semantic["per_label_metrics"][label]["f1"] if semantic else None
        semantic_text = f"{semantic_f1:.3f}" if semantic_f1 is not None else "unavailable"
        lines.append(f"{label},{lexical_f1:.3f},{semantic_text}")
    return lines


def _format_per_label_metrics(title: str, metrics: dict) -> list[str]:
    lines = [title, "label,precision,recall,f1"]
    per_label_metrics = metrics["per_label_metrics"]
    for label in BASELINE_LABELS:
        label_metrics = per_label_metrics[label]
        lines.append(
            f"{label},"
            f"{label_metrics['precision']:.3f},"
            f"{label_metrics['recall']:.3f},"
            f"{label_metrics['f1']:.3f}"
        )
    return lines


def _format_confusion_matrix(title: str, metrics: dict) -> list[str]:
    lines = [title, "expected\\predicted," + ",".join(BASELINE_LABELS)]
    matrix = metrics["confusion_matrix"]
    for expected in BASELINE_LABELS:
        counts = ",".join(str(matrix[expected].get(predicted, 0)) for predicted in BASELINE_LABELS)
        lines.append(f"{expected},{counts}")
    return lines


def _format_interpretation(comparison: dict) -> list[str]:
    if not comparison["semantic_available"]:
        return [
            "Interpretation:",
            "Semantic similarity could not be evaluated in this environment.",
            "The lexical baseline remains the only measured result for this run.",
            "A semantic comparison should be rerun when the local SentenceTransformer model is available.",
        ]

    lexical = comparison["lexical"]
    semantic = comparison["semantic"]
    lexical_correct_f1 = lexical["per_label_metrics"]["CORRECT"]["f1"]
    semantic_correct_f1 = semantic["per_label_metrics"]["CORRECT"]["f1"]
    lexical_partial_f1 = lexical["per_label_metrics"]["PARTIALLY_CORRECT"]["f1"]
    semantic_partial_f1 = semantic["per_label_metrics"]["PARTIALLY_CORRECT"]["f1"]
    weak_labels = ["MISSING_KEY_CONCEPT", "MISCONCEPTION"]
    weak_improved = any(
        semantic["per_label_metrics"][label]["f1"] > lexical["per_label_metrics"][label]["f1"]
        for label in weak_labels
    )

    return [
        "Interpretation:",
        (
            "Semantic similarity improved correct paraphrases."
            if semantic_correct_f1 > lexical_correct_f1
            else "Semantic similarity did not improve correct paraphrase F1 in this run."
        ),
        (
            "Semantic similarity improved partial-answer recognition."
            if semantic_partial_f1 > lexical_partial_f1
            else "Semantic similarity did not improve partial-answer F1 in this run."
        ),
        (
            "Semantic similarity helped at least one diagnosis label."
            if weak_improved
            else "Missing key concept and misconception labels remain weak."
        ),
        "Semantic similarity is still not enough if diagnosis labels remain weak; a classifier may be needed later after more data exists.",
    ]


def format_comparison_report(dataset_path: Path, comparison: dict) -> str:
    """Return a readable lexical vs semantic comparison report."""
    lexical = comparison["lexical"]
    lines = [
        "Answer Evaluation Baseline Comparison",
        f"Dataset: {dataset_path}",
        f"Total rows: {lexical['total_examples']}",
        f"Lexical accuracy: {lexical['accuracy']:.3f}",
    ]

    if comparison["semantic_available"]:
        lines.append(f"Semantic accuracy: {comparison['semantic']['accuracy']:.3f}")
    else:
        lines.append(f"Semantic accuracy: unavailable ({comparison['semantic_error']})")

    lines.extend(["", *_format_per_label_f1_comparison(comparison), ""])
    lines.extend(_format_per_label_metrics("Lexical per-label metrics:", lexical))

    if comparison["semantic_available"]:
        lines.extend(["", *_format_per_label_metrics("Semantic per-label metrics:", comparison["semantic"])])

    lines.append("")
    lines.extend(_format_confusion_matrix("Lexical confusion matrix:", lexical))

    if comparison["semantic_available"]:
        lines.extend(["", *_format_confusion_matrix("Semantic confusion matrix:", comparison["semantic"])])

    lines.extend(["", *_format_interpretation(comparison)])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    dataset_path = args.dataset
    try:
        rows = load_dataset(dataset_path)
    except ValueError as exc:
        print(str(exc))
        return 1

    comparison = compare_baselines(rows)
    print(format_comparison_report(dataset_path, comparison))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
