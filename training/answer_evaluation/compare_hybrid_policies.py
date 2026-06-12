"""Compare semantic-hybrid arbitration policies on the expanded dataset."""

import argparse
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import (
    HYBRID_POLICIES,
    HybridAnswerEvaluator,
)
from services.answer_evaluation.models import (
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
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
POLICY_COMPARISON_PATH = ANALYSIS_DIR / "hybrid_policy_comparison.csv"
POLICY_ERROR_SUMMARY_PATH = ANALYSIS_DIR / "hybrid_policy_error_summary.csv"


class UnavailableSemanticEvaluator:
    """Semantic evaluator stub used when the local semantic model is unavailable."""

    def evaluate(self, input_data) -> EvaluationResult:
        return EvaluationResult(
            label=EvaluationLabel.INCORRECT,
            score=0.0,
            confidence=ConfidenceLevel.LOW,
            diagnosis="semantic unavailable",
            feedback="semantic unavailable",
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=None,
        )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Compare hybrid arbitration policies.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="Path to the answer evaluation CSV dataset.",
    )
    return parser.parse_args(argv)


def _semantic_evaluator_for_run() -> tuple[object, bool]:
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if semantic_model_available(semantic_evaluator):
        return semantic_evaluator, True
    return UnavailableSemanticEvaluator(), False


def evaluate_policy_rows(
    rows: list[dict[str, str]],
    policy: str,
    semantic_evaluator: object | None = None,
) -> dict:
    """Evaluate dataset rows with one hybrid arbitration policy."""
    y_true: list[str] = []
    y_pred: list[str] = []
    traces = []

    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            similarity_evaluator=SimilarityAnswerEvaluator(use_semantic_model=False),
            semantic_similarity_evaluator=semantic_evaluator,
            policy=policy,
        )
        trace = evaluator.evaluate_with_trace(build_input(row))
        y_true.append(row["label"])
        y_pred.append(trace.result.label.value)
        traces.append(trace)

    return {
        "policy": policy,
        "total_examples": len(rows),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS),
        "confusion_matrix": calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS),
        "y_true": y_true,
        "y_pred": y_pred,
        "traces": traces,
    }


def calculate_error_summary(metrics: dict) -> dict[str, int]:
    """Return focused error counts used to compare policy tradeoffs."""
    y_true = metrics["y_true"]
    y_pred = metrics["y_pred"]
    return {
        "false_missing_key_concept": sum(
            1
            for expected, predicted in zip(y_true, y_pred)
            if predicted == EvaluationLabel.MISSING_KEY_CONCEPT.value
            and expected != EvaluationLabel.MISSING_KEY_CONCEPT.value
        ),
        "correct_answers_downgraded": sum(
            1
            for expected, predicted in zip(y_true, y_pred)
            if expected == EvaluationLabel.CORRECT.value and predicted != EvaluationLabel.CORRECT.value
        ),
        "missed_misconception": sum(
            1
            for expected, predicted in zip(y_true, y_pred)
            if expected == EvaluationLabel.MISCONCEPTION.value
            and predicted != EvaluationLabel.MISCONCEPTION.value
        ),
        "off_topic_not_detected": sum(
            1
            for expected, predicted in zip(y_true, y_pred)
            if expected == EvaluationLabel.OFF_TOPIC.value and predicted != EvaluationLabel.OFF_TOPIC.value
        ),
    }


def compare_policies(rows: list[dict[str, str]]) -> dict:
    """Evaluate all candidate policies and return metrics plus semantic availability."""
    semantic_evaluator, semantic_available = _semantic_evaluator_for_run()
    policies = {}
    for policy in HYBRID_POLICIES:
        evaluator = None if policy == "current_hybrid_v2" else semantic_evaluator
        policies[policy] = evaluate_policy_rows(rows, policy, evaluator)
    return {
        "semantic_available": semantic_available,
        "policies": policies,
    }


def comparison_rows(comparison: dict) -> list[dict[str, str]]:
    """Return CSV-ready policy metric rows."""
    rows = []
    for policy, metrics in comparison["policies"].items():
        per_label = metrics["per_label_metrics"]
        rows.append(
            {
                "policy": policy,
                "accuracy": f"{metrics['accuracy']:.3f}",
                "correct_f1": f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f}",
                "partially_correct_f1": f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f}",
                "missing_key_concept_f1": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f}",
                "misconception_f1": f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f}",
                "incorrect_f1": f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f}",
                "off_topic_f1": f"{per_label[EvaluationLabel.OFF_TOPIC.value]['f1']:.3f}",
            }
        )
    return rows


def error_summary_rows(comparison: dict) -> list[dict[str, str]]:
    """Return CSV-ready focused error summary rows."""
    rows = []
    for policy, metrics in comparison["policies"].items():
        summary = calculate_error_summary(metrics)
        rows.append(
            {
                "policy": policy,
                "false_missing_key_concept": str(summary["false_missing_key_concept"]),
                "correct_answers_downgraded": str(summary["correct_answers_downgraded"]),
                "missed_misconception": str(summary["missed_misconception"]),
                "off_topic_not_detected": str(summary["off_topic_not_detected"]),
            }
        )
    return rows


def write_policy_csvs(comparison: dict, output_dir: Path = ANALYSIS_DIR) -> dict[str, Path]:
    """Write policy comparison CSV outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "hybrid_policy_comparison.csv"
    error_path = output_dir / "hybrid_policy_error_summary.csv"

    metric_rows = comparison_rows(comparison)
    with comparison_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(metric_rows[0]))
        writer.writeheader()
        writer.writerows(metric_rows)

    summary_rows = error_summary_rows(comparison)
    with error_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)

    return {
        "comparison": comparison_path,
        "error_summary": error_path,
    }


def format_policy_comparison_report(dataset_path: Path, comparison: dict) -> str:
    """Return a readable policy comparison report."""
    lines = [
        "Hybrid Policy Comparison",
        f"Dataset: {dataset_path}",
        f"Total rows: {next(iter(comparison['policies'].values()))['total_examples']}",
        f"Semantic model available: {str(comparison['semantic_available']).lower()}",
        "",
        "Policy metrics:",
        "policy,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_F1",
    ]
    for row in comparison_rows(comparison):
        lines.append(
            f"{row['policy']},{row['accuracy']},{row['correct_f1']},"
            f"{row['partially_correct_f1']},{row['missing_key_concept_f1']},"
            f"{row['misconception_f1']},{row['incorrect_f1']},{row['off_topic_f1']}"
        )

    lines.extend(
        [
            "",
            "Focused error summary:",
            "policy,false_MISSING_KEY_CONCEPT,correct_answers_downgraded,missed_MISCONCEPTION,off_topic_not_detected",
        ]
    )
    for row in error_summary_rows(comparison):
        lines.append(
            f"{row['policy']},{row['false_missing_key_concept']},"
            f"{row['correct_answers_downgraded']},{row['missed_misconception']},"
            f"{row['off_topic_not_detected']}"
        )

    lines.extend(["", "Confusion matrices:"])
    for policy, metrics in comparison["policies"].items():
        lines.extend(["", policy, "expected\\predicted," + ",".join(BASELINE_LABELS)])
        matrix = metrics["confusion_matrix"]
        for expected in BASELINE_LABELS:
            counts = ",".join(str(matrix[expected].get(predicted, 0)) for predicted in BASELINE_LABELS)
            lines.append(f"{expected},{counts}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_dataset(args.dataset)
    except ValueError as exc:
        print(str(exc))
        return 1

    comparison = compare_policies(rows)
    outputs = write_policy_csvs(comparison)
    print(format_policy_comparison_report(args.dataset, comparison))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
