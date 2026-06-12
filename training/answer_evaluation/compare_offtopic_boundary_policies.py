"""Compare controlled OFF_TOPIC boundary policies."""

import argparse
import csv
from collections import Counter
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import (
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    HybridAnswerEvaluator,
)
from services.answer_evaluation.models import EvaluationLabel
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator
from training.answer_evaluation.compare_baselines import semantic_model_available
from training.answer_evaluation.compare_evaluators import DEFAULT_DATASET_PATH, build_input
from training.answer_evaluation.evaluate_baseline import (
    BASELINE_LABELS,
    calculate_accuracy,
    calculate_confusion_matrix,
    calculate_per_label_metrics,
    load_dataset,
)


ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis"
COMPARISON_PATH = ANALYSIS_DIR / "offtopic_boundary_policy_comparison.csv"
ERROR_SUMMARY_PATH = ANALYSIS_DIR / "offtopic_boundary_error_summary.csv"

CURRENT_BEST_CONTROL = "current_best_control"
OFFTOPIC_BOUNDARY_CANDIDATES = [
    CURRENT_BEST_CONTROL,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
]

CANDIDATE_TO_POLICY = {
    CURRENT_BEST_CONTROL: MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY: OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY: OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY: OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY: OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY: OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare OFF_TOPIC boundary policies.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="Path to the answer evaluation CSV dataset.",
    )
    return parser.parse_args(argv)


def _semantic_evaluator_for_run() -> SimilarityAnswerEvaluator | None:
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if semantic_model_available(semantic_evaluator):
        return semantic_evaluator
    return None


def evaluate_candidate_rows(
    rows: list[dict[str, str]],
    candidate: str,
    semantic_evaluator: SimilarityAnswerEvaluator | None,
) -> dict:
    """Evaluate rows with one OFF_TOPIC candidate policy."""
    policy = CANDIDATE_TO_POLICY[candidate]
    y_true: list[str] = []
    y_pred: list[str] = []

    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            semantic_similarity_evaluator=semantic_evaluator,
            policy=policy,
        )
        result = evaluator.evaluate(build_input(row))
        y_true.append(row["label"])
        y_pred.append(result.label.value)

    per_label = calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS)
    confusion = calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS)
    confused_pairs = Counter(
        (expected, predicted)
        for expected, predicted in zip(y_true, y_pred)
        if expected != predicted
    )
    expected_errors = Counter(
        expected for expected, predicted in zip(y_true, y_pred) if expected != predicted
    )
    predicted_errors = Counter(
        predicted for expected, predicted in zip(y_true, y_pred) if expected != predicted
    )
    total_errors = sum(1 for expected, predicted in zip(y_true, y_pred) if expected != predicted)
    return {
        "candidate": candidate,
        "policy": policy,
        "total_examples": len(y_true),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": per_label,
        "confusion_matrix": confusion,
        "total_errors": total_errors,
        "top_confused_pairs": confused_pairs,
        "errors_by_expected_label": expected_errors,
        "errors_by_predicted_label": predicted_errors,
        "false_offtopic_related": sum(
            1
            for expected, predicted in zip(y_true, y_pred)
            if predicted == EvaluationLabel.OFF_TOPIC.value
            and expected != EvaluationLabel.OFF_TOPIC.value
        ),
        "missing_key_concept_to_offtopic": confused_pairs[
            (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.OFF_TOPIC.value)
        ],
        "partially_correct_to_offtopic": confused_pairs[
            (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.OFF_TOPIC.value)
        ],
        "correct_to_offtopic": confused_pairs[
            (EvaluationLabel.CORRECT.value, EvaluationLabel.OFF_TOPIC.value)
        ],
        "misconception_to_offtopic": confused_pairs[
            (EvaluationLabel.MISCONCEPTION.value, EvaluationLabel.OFF_TOPIC.value)
        ],
    }


def compare_candidates(rows: list[dict[str, str]]) -> dict:
    """Evaluate all OFF_TOPIC boundary candidates."""
    semantic_evaluator = _semantic_evaluator_for_run()
    return {
        candidate: evaluate_candidate_rows(rows, candidate, semantic_evaluator)
        for candidate in OFFTOPIC_BOUNDARY_CANDIDATES
    }


def _comparison_row(metrics: dict) -> dict[str, str]:
    per_label = metrics["per_label_metrics"]
    off_topic = per_label[EvaluationLabel.OFF_TOPIC.value]
    return {
        "candidate": metrics["candidate"],
        "policy": metrics["policy"],
        "accuracy": f"{metrics['accuracy']:.3f}",
        "correct_f1": f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f}",
        "partially_correct_f1": f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f}",
        "missing_key_concept_f1": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f}",
        "misconception_f1": f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f}",
        "incorrect_f1": f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f}",
        "off_topic_precision": f"{off_topic['precision']:.3f}",
        "off_topic_recall": f"{off_topic['recall']:.3f}",
        "off_topic_f1": f"{off_topic['f1']:.3f}",
        "true_offtopic_recall": f"{off_topic['recall']:.3f}",
    }


def _error_row(metrics: dict) -> dict[str, str]:
    return {
        "candidate": metrics["candidate"],
        "total_errors": str(metrics["total_errors"]),
        "false_offtopic_related": str(metrics["false_offtopic_related"]),
        "missing_key_concept_to_offtopic": str(metrics["missing_key_concept_to_offtopic"]),
        "partially_correct_to_offtopic": str(metrics["partially_correct_to_offtopic"]),
        "correct_to_offtopic": str(metrics["correct_to_offtopic"]),
        "misconception_to_offtopic": str(metrics["misconception_to_offtopic"]),
        "errors_by_expected_label": "; ".join(
            f"{label}:{count}" for label, count in metrics["errors_by_expected_label"].most_common()
        ),
        "errors_by_predicted_label": "; ".join(
            f"{label}:{count}" for label, count in metrics["errors_by_predicted_label"].most_common()
        ),
        "top_confused_pairs": "; ".join(
            f"{expected}->{predicted}:{count}"
            for (expected, predicted), count in metrics["top_confused_pairs"].most_common(5)
        ),
    }


def write_comparison_csvs(comparison: dict, output_dir: Path = ANALYSIS_DIR) -> dict[str, Path]:
    """Write OFF_TOPIC comparison CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "offtopic_boundary_policy_comparison.csv"
    error_path = output_dir / "offtopic_boundary_error_summary.csv"

    metric_rows = [_comparison_row(metrics) for metrics in comparison.values()]
    with comparison_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(metric_rows[0]))
        writer.writeheader()
        writer.writerows(metric_rows)

    error_rows = [_error_row(metrics) for metrics in comparison.values()]
    with error_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(error_rows[0]))
        writer.writeheader()
        writer.writerows(error_rows)

    return {"comparison": comparison_path, "error_summary": error_path}


def format_report(comparison: dict) -> str:
    """Return readable OFF_TOPIC policy comparison report."""
    lines = [
        "OFF_TOPIC Boundary Policy Comparison",
        "candidate,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_precision,OFF_TOPIC_recall,OFF_TOPIC_F1",
    ]
    for metrics in comparison.values():
        row = _comparison_row(metrics)
        lines.append(
            f"{row['candidate']},{row['accuracy']},{row['correct_f1']},"
            f"{row['partially_correct_f1']},{row['missing_key_concept_f1']},"
            f"{row['misconception_f1']},{row['incorrect_f1']},{row['off_topic_precision']},"
            f"{row['off_topic_recall']},{row['off_topic_f1']}"
        )
    lines.extend(
        [
            "",
            "Focused OFF_TOPIC errors:",
            "candidate,total_errors,false_OFF_TOPIC,MISSING_KEY_CONCEPT_to_OFF_TOPIC,PARTIALLY_CORRECT_to_OFF_TOPIC,CORRECT_to_OFF_TOPIC,MISCONCEPTION_to_OFF_TOPIC",
        ]
    )
    for metrics in comparison.values():
        row = _error_row(metrics)
        lines.append(
            f"{row['candidate']},{row['total_errors']},{row['false_offtopic_related']},"
            f"{row['missing_key_concept_to_offtopic']},{row['partially_correct_to_offtopic']},"
            f"{row['correct_to_offtopic']},{row['misconception_to_offtopic']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_dataset(args.dataset)
    except ValueError as exc:
        print(str(exc))
        return 1

    comparison = compare_candidates(rows)
    outputs = write_comparison_csvs(comparison)
    print(format_report(comparison))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
