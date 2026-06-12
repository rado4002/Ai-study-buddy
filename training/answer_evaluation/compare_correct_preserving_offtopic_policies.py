"""Compare correct-preserving OFF_TOPIC arbitration candidates."""

import argparse
import csv
from collections import Counter
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import (
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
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
COMPARISON_PATH = ANALYSIS_DIR / "correct_preserving_offtopic_policy_comparison.csv"
ERROR_SUMMARY_PATH = ANALYSIS_DIR / "correct_preserving_offtopic_error_summary.csv"

CURRENT_BEST_CONTROL = "current_best_control"
BEST_OFFTOPIC_CANDIDATE_REPLAY = "best_offtopic_candidate_replay"

CORRECT_PRESERVING_CANDIDATES = [
    CURRENT_BEST_CONTROL,
    BEST_OFFTOPIC_CANDIDATE_REPLAY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
]

CANDIDATE_TO_POLICY = {
    CURRENT_BEST_CONTROL: MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    BEST_OFFTOPIC_CANDIDATE_REPLAY: OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY: CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY: SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY: CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY: CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare correct-preserving OFF_TOPIC policies.")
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


def _evaluate_policy_predictions(
    rows: list[dict[str, str]],
    policy: str,
    semantic_evaluator: SimilarityAnswerEvaluator | None,
) -> list[str]:
    predictions: list[str] = []
    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            semantic_similarity_evaluator=semantic_evaluator,
            policy=policy,
        )
        predictions.append(evaluator.evaluate(build_input(row)).label.value)
    return predictions


def evaluate_candidate_rows(
    rows: list[dict[str, str]],
    candidate: str,
    semantic_evaluator: SimilarityAnswerEvaluator | None,
    control_predictions: list[str] | None = None,
) -> dict:
    """Evaluate rows with one correct-preserving OFF_TOPIC candidate."""
    policy = CANDIDATE_TO_POLICY[candidate]
    y_true = [row["label"] for row in rows]
    y_pred = _evaluate_policy_predictions(rows, policy, semantic_evaluator)
    if control_predictions is None:
        control_predictions = _evaluate_policy_predictions(
            rows,
            MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
            semantic_evaluator,
        )

    per_label = calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS)
    confusion = calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS)
    confused_pairs = Counter(
        (expected, predicted)
        for expected, predicted in zip(y_true, y_pred)
        if expected != predicted
    )
    total_errors = sum(1 for expected, predicted in zip(y_true, y_pred) if expected != predicted)
    false_offtopic_related = sum(
        1
        for expected, predicted in zip(y_true, y_pred)
        if predicted == EvaluationLabel.OFF_TOPIC.value and expected != EvaluationLabel.OFF_TOPIC.value
    )
    correct_regressions = sum(
        1
        for expected, current_prediction, candidate_prediction in zip(y_true, control_predictions, y_pred)
        if expected == EvaluationLabel.CORRECT.value
        and current_prediction == EvaluationLabel.CORRECT.value
        and candidate_prediction != EvaluationLabel.CORRECT.value
    )
    correct_downgraded = sum(
        1
        for expected, predicted in zip(y_true, y_pred)
        if expected == EvaluationLabel.CORRECT.value and predicted != EvaluationLabel.CORRECT.value
    )
    return {
        "candidate": candidate,
        "policy": policy,
        "total_examples": len(y_true),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": per_label,
        "confusion_matrix": confusion,
        "confusion_matrix_text": _format_confusion_matrix_inline(confusion),
        "total_errors": total_errors,
        "top_confused_pairs": confused_pairs,
        "errors_by_expected_label": Counter(
            expected for expected, predicted in zip(y_true, y_pred) if expected != predicted
        ),
        "errors_by_predicted_label": Counter(
            predicted for expected, predicted in zip(y_true, y_pred) if expected != predicted
        ),
        "false_offtopic_related": false_offtopic_related,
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
        "correct_regression_count": correct_regressions,
        "correct_answers_downgraded_count": correct_downgraded,
    }


def compare_candidates(rows: list[dict[str, str]]) -> dict:
    """Evaluate all Step 24 correct-preserving OFF_TOPIC candidates."""
    semantic_evaluator = _semantic_evaluator_for_run()
    control_predictions = _evaluate_policy_predictions(
        rows,
        MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
        semantic_evaluator,
    )
    return {
        candidate: evaluate_candidate_rows(rows, candidate, semantic_evaluator, control_predictions)
        for candidate in CORRECT_PRESERVING_CANDIDATES
    }


def candidate_passes_gates(metrics: dict) -> bool:
    """Return whether a candidate passes Step 24 hard gates."""
    per_label = metrics["per_label_metrics"]
    return (
        metrics["accuracy"] >= 0.504
        and per_label[EvaluationLabel.CORRECT.value]["f1"] >= 0.50
        and per_label[EvaluationLabel.MISCONCEPTION.value]["f1"] >= 0.90
        and per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]["f1"] > 0.0
        and per_label[EvaluationLabel.OFF_TOPIC.value]["recall"] > 0.0
        and metrics["total_errors"] <= 119
    )


def select_best_candidate(comparison: dict) -> str:
    """Select the best balanced candidate or keep the current control."""
    passing = [
        metrics
        for name, metrics in comparison.items()
        if name != CURRENT_BEST_CONTROL and candidate_passes_gates(metrics)
    ]
    if not passing:
        return CURRENT_BEST_CONTROL
    passing.sort(
        key=lambda metrics: (
            metrics["false_offtopic_related"],
            -metrics["per_label_metrics"][EvaluationLabel.CORRECT.value]["f1"],
            metrics["total_errors"],
            -metrics["accuracy"],
        )
    )
    return passing[0]["candidate"]


def _format_confusion_matrix_inline(matrix: dict[str, dict[str, int]]) -> str:
    return "; ".join(
        f"{expected}->" + "|".join(f"{predicted}:{matrix[expected].get(predicted, 0)}" for predicted in BASELINE_LABELS)
        for expected in BASELINE_LABELS
    )


def _comparison_row(metrics: dict) -> dict[str, str]:
    per_label = metrics["per_label_metrics"]
    off_topic = per_label[EvaluationLabel.OFF_TOPIC.value]
    return {
        "candidate": metrics["candidate"],
        "policy": metrics["policy"],
        "accuracy": f"{metrics['accuracy']:.3f}",
        "total_errors": str(metrics["total_errors"]),
        "correct_precision": f"{per_label[EvaluationLabel.CORRECT.value]['precision']:.3f}",
        "correct_recall": f"{per_label[EvaluationLabel.CORRECT.value]['recall']:.3f}",
        "correct_f1": f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f}",
        "partially_correct_f1": f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f}",
        "missing_key_concept_f1": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f}",
        "misconception_f1": f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f}",
        "incorrect_f1": f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f}",
        "off_topic_precision": f"{off_topic['precision']:.3f}",
        "off_topic_recall": f"{off_topic['recall']:.3f}",
        "off_topic_f1": f"{off_topic['f1']:.3f}",
        "true_offtopic_recall": f"{off_topic['recall']:.3f}",
        "passes_hard_gates": str(candidate_passes_gates(metrics)).lower(),
    }


def _error_row(metrics: dict) -> dict[str, str]:
    return {
        "candidate": metrics["candidate"],
        "total_errors": str(metrics["total_errors"]),
        "false_offtopic_related": str(metrics["false_offtopic_related"]),
        "missing_key_concept_to_offtopic": str(metrics["missing_key_concept_to_offtopic"]),
        "partially_correct_to_offtopic": str(metrics["partially_correct_to_offtopic"]),
        "correct_regression_count": str(metrics["correct_regression_count"]),
        "correct_answers_downgraded_count": str(metrics["correct_answers_downgraded_count"]),
        "correct_to_offtopic": str(metrics["correct_to_offtopic"]),
        "misconception_to_offtopic": str(metrics["misconception_to_offtopic"]),
        "confusion_matrix": metrics["confusion_matrix_text"],
        "errors_by_expected_label": "; ".join(
            f"{label}:{count}" for label, count in metrics["errors_by_expected_label"].most_common()
        ),
        "errors_by_predicted_label": "; ".join(
            f"{label}:{count}" for label, count in metrics["errors_by_predicted_label"].most_common()
        ),
        "top_confused_pairs": "; ".join(
            f"{expected}->{predicted}:{count}"
            for (expected, predicted), count in metrics["top_confused_pairs"].most_common(6)
        ),
    }


def write_comparison_csvs(comparison: dict, output_dir: Path = ANALYSIS_DIR) -> dict[str, Path]:
    """Write correct-preserving OFF_TOPIC comparison CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "correct_preserving_offtopic_policy_comparison.csv"
    error_path = output_dir / "correct_preserving_offtopic_error_summary.csv"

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
    """Return readable correct-preserving OFF_TOPIC comparison report."""
    lines = [
        "Correct-Preserving OFF_TOPIC Policy Comparison",
        "candidate,accuracy,total_errors,CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,OFF_TOPIC_recall,OFF_TOPIC_F1,false_OFF_TOPIC_related,CORRECT_regressions,CORRECT_downgraded,passes_hard_gates",
    ]
    for metrics in comparison.values():
        row = _comparison_row(metrics)
        error_row = _error_row(metrics)
        lines.append(
            f"{row['candidate']},{row['accuracy']},{row['total_errors']},{row['correct_f1']},"
            f"{row['missing_key_concept_f1']},{row['misconception_f1']},{row['off_topic_recall']},"
            f"{row['off_topic_f1']},{error_row['false_offtopic_related']},"
            f"{error_row['correct_regression_count']},{error_row['correct_answers_downgraded_count']},"
            f"{row['passes_hard_gates']}"
        )
    lines.extend(
        [
            "",
            f"Selected candidate: {select_best_candidate(comparison)}",
        ]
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
