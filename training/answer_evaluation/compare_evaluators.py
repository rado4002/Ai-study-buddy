"""Compare lexical, semantic, and hybrid answer evaluators."""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import HybridAnswerEvaluator
from services.answer_evaluation.models import AnswerEvaluationInput
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator
from training.answer_evaluation.evaluate_baseline import (
    BASELINE_LABELS,
    calculate_accuracy,
    calculate_confusion_matrix,
    calculate_per_label_metrics,
    load_dataset,
)
from training.answer_evaluation.compare_baselines import semantic_model_available


DEFAULT_DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "cs_short_answer_dataset_v2.csv"
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Compare answer evaluation implementations.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="Path to the answer evaluation CSV dataset.",
    )
    return parser.parse_args(argv)


def build_input(row: dict[str, str]) -> AnswerEvaluationInput:
    """Build evaluator input from one dataset row."""
    return AnswerEvaluationInput(
        question=row["question"],
        reference_answer=row["reference_answer"],
        student_answer=row["student_answer"],
        subject=row.get("subject"),
        topic=row.get("topic"),
        difficulty=row.get("difficulty"),
        learning_level=row.get("learning_level"),
    )


def metrics_from_predictions(y_true: list[str], y_pred: list[str]) -> dict:
    """Return standard metrics for predictions."""
    return {
        "total_examples": len(y_true),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS),
        "confusion_matrix": calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS),
        "y_true": y_true,
        "y_pred": y_pred,
    }


def evaluate_similarity_rows(
    rows: list[dict[str, str]],
    use_semantic_model: bool,
) -> dict:
    """Evaluate rows using SimilarityAnswerEvaluator."""
    evaluator = SimilarityAnswerEvaluator(use_semantic_model=use_semantic_model)
    y_true: list[str] = []
    y_pred: list[str] = []

    for row in rows:
        result = evaluator.evaluate(build_input(row))
        y_true.append(row["label"])
        y_pred.append(result.label.value)

    return metrics_from_predictions(y_true, y_pred)


def evaluate_hybrid_rows(rows: list[dict[str, str]]) -> dict:
    """Evaluate rows using HybridAnswerEvaluator with per-row concepts."""
    return evaluate_hybrid_rows_with_semantic(rows)


def evaluate_hybrid_rows_with_semantic(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
) -> dict:
    """Evaluate rows using HybridAnswerEvaluator with optional semantic arbitration."""
    y_true: list[str] = []
    y_pred: list[str] = []

    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            similarity_evaluator=SimilarityAnswerEvaluator(use_semantic_model=False),
            semantic_similarity_evaluator=semantic_evaluator,
        )
        result = evaluator.evaluate(build_input(row))
        y_true.append(row["label"])
        y_pred.append(result.label.value)

    return metrics_from_predictions(y_true, y_pred)


def compare_evaluators(rows: list[dict[str, str]]) -> dict:
    """Return metrics for lexical, semantic, and hybrid evaluators."""
    lexical = evaluate_similarity_rows(rows, use_semantic_model=False)

    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if not semantic_model_available(semantic_evaluator):
        hybrid = evaluate_hybrid_rows_with_semantic(rows)
        return {
            "lexical": lexical,
            "semantic": None,
            "semantic_available": False,
            "semantic_error": "Semantic model could not load or generate embeddings locally.",
            "hybrid": hybrid,
        }

    semantic = evaluate_similarity_rows(rows, use_semantic_model=True)
    hybrid = evaluate_hybrid_rows_with_semantic(rows, semantic_evaluator)
    return {
        "lexical": lexical,
        "semantic": semantic,
        "semantic_available": True,
        "semantic_error": None,
        "hybrid": hybrid,
    }


def _format_per_label_metrics(title: str, metrics: dict) -> list[str]:
    lines = [title, "label,precision,recall,f1"]
    for label in BASELINE_LABELS:
        label_metrics = metrics["per_label_metrics"][label]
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


def _format_side_by_side(comparison: dict) -> list[str]:
    lines = [
        "Side-by-side F1 comparison:",
        "label,lexical_f1,semantic_f1,hybrid_f1",
    ]
    lexical = comparison["lexical"]["per_label_metrics"]
    semantic = comparison["semantic"]["per_label_metrics"] if comparison["semantic"] else None
    hybrid = comparison["hybrid"]["per_label_metrics"]

    for label in BASELINE_LABELS:
        semantic_text = f"{semantic[label]['f1']:.3f}" if semantic else "unavailable"
        lines.append(
            f"{label},"
            f"{lexical[label]['f1']:.3f},"
            f"{semantic_text},"
            f"{hybrid[label]['f1']:.3f}"
        )
    return lines


def _format_interpretation(comparison: dict) -> list[str]:
    hybrid = comparison["hybrid"]["per_label_metrics"]
    semantic = comparison["semantic"]["per_label_metrics"] if comparison["semantic"] else None
    missing_improved = hybrid["MISSING_KEY_CONCEPT"]["f1"] > 0.0
    misconception_improved = hybrid["MISCONCEPTION"]["f1"] > 0.0
    off_topic_f1 = hybrid["OFF_TOPIC"]["f1"]
    correct_f1 = hybrid["CORRECT"]["f1"]

    lines = [
        "Interpretation:",
        (
            "Hybrid improved missing-key-concept F1 above zero."
            if missing_improved
            else "Hybrid did not improve missing-key-concept F1 above zero."
        ),
        (
            "Hybrid improved misconception F1 above zero."
            if misconception_improved
            else "Hybrid did not improve misconception F1 above zero."
        ),
        f"Hybrid OFF_TOPIC F1: {off_topic_f1:.3f}",
        f"Hybrid CORRECT F1: {correct_f1:.3f}",
    ]
    if semantic:
        lines.append(
            "Hybrid should be read as a diagnostic-rule baseline, not a semantic replacement."
        )
    else:
        lines.append(
            "Semantic results were unavailable in this environment, so compare hybrid mainly against lexical for this run."
        )
    return lines


def format_evaluator_comparison_report(dataset_path: Path, comparison: dict) -> str:
    """Return a readable comparison report."""
    lines = [
        "Answer Evaluation Evaluator Comparison",
        f"Dataset: {dataset_path}",
        f"Total rows: {comparison['lexical']['total_examples']}",
        f"Lexical accuracy: {comparison['lexical']['accuracy']:.3f}",
    ]
    if comparison["semantic_available"]:
        lines.append(f"Semantic accuracy: {comparison['semantic']['accuracy']:.3f}")
    else:
        lines.append(f"Semantic accuracy: unavailable ({comparison['semantic_error']})")
    lines.append(f"Hybrid accuracy: {comparison['hybrid']['accuracy']:.3f}")

    lines.extend(["", *_format_side_by_side(comparison), ""])
    lines.extend(_format_per_label_metrics("Lexical per-label metrics:", comparison["lexical"]))
    if comparison["semantic_available"]:
        lines.extend(["", *_format_per_label_metrics("Semantic per-label metrics:", comparison["semantic"])])
    lines.extend(["", *_format_per_label_metrics("Hybrid per-label metrics:", comparison["hybrid"])])

    lines.extend(["", *_format_confusion_matrix("Lexical confusion matrix:", comparison["lexical"])])
    if comparison["semantic_available"]:
        lines.extend(["", *_format_confusion_matrix("Semantic confusion matrix:", comparison["semantic"])])
    lines.extend(["", *_format_confusion_matrix("Hybrid confusion matrix:", comparison["hybrid"])])
    lines.extend(["", *_format_interpretation(comparison)])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_dataset(args.dataset)
    except ValueError as exc:
        print(str(exc))
        return 1

    comparison = compare_evaluators(rows)
    print(format_evaluator_comparison_report(args.dataset, comparison))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
