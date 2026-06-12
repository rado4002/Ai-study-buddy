"""Compare a narrow missing-key-concept vs incorrect boundary candidate."""

import csv
from collections import Counter
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import (
    MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    HybridAnswerEvaluator,
)
from services.answer_evaluation.models import EvaluationLabel
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator
from training.answer_evaluation.compare_baselines import semantic_model_available
from training.answer_evaluation.compare_evaluators import build_input
from training.answer_evaluation.evaluate_baseline import (
    BASELINE_LABELS,
    calculate_accuracy,
    calculate_confusion_matrix,
    calculate_per_label_metrics,
    load_dataset,
)


DEFAULT_DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "cs_short_answer_dataset_v2.csv"
)
ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis"
COMPARISON_PATH = ANALYSIS_DIR / "missing_incorrect_boundary_comparison.csv"
ERROR_SUMMARY_PATH = ANALYSIS_DIR / "missing_incorrect_boundary_error_summary.csv"

CURRENT_DEFAULT_CONTROL = "current_default_control"
MISSING_INCORRECT_BOUNDARY_CANDIDATE = "missing_incorrect_boundary_guard_v1"

CANDIDATES = {
    CURRENT_DEFAULT_CONTROL: SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    MISSING_INCORRECT_BOUNDARY_CANDIDATE: MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
}


def _semantic_evaluator_for_run() -> SimilarityAnswerEvaluator | None:
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if semantic_model_available(semantic_evaluator):
        return semantic_evaluator
    return None


def evaluate_candidate_rows(
    rows: list[dict[str, str]],
    policy: str,
    semantic_evaluator: SimilarityAnswerEvaluator | None,
) -> dict:
    """Evaluate rows for one candidate policy."""
    y_true = []
    y_pred = []
    predictions = []
    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            semantic_similarity_evaluator=semantic_evaluator,
            policy=policy,
        )
        trace = evaluator.evaluate_with_trace(build_input(row))
        expected = row["label"]
        predicted = trace.result.label.value
        y_true.append(expected)
        y_pred.append(predicted)
        predictions.append(
            {
                "id": row["id"],
                "topic": row.get("topic", ""),
                "expected_label": expected,
                "predicted_label": predicted,
                "correct_or_wrong": "correct" if expected == predicted else "wrong",
                "final_decision_rule": trace.final_decision_rule_fired,
                "semantic_similarity": (
                    f"{trace.semantic_similarity:.4f}" if trace.semantic_similarity is not None else ""
                ),
                "semantic_baseline_label": (
                    trace.semantic_baseline_label.value if trace.semantic_baseline_label else ""
                ),
                "concept_coverage_ratio": f"{trace.concept_coverage_ratio:.4f}",
                "present_concepts": "; ".join(trace.present_concepts),
                "missing_concepts": "; ".join(trace.missing_concepts),
            }
        )

    per_label = calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS)
    confusion = calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS)
    errors = [prediction for prediction in predictions if prediction["correct_or_wrong"] == "wrong"]
    return {
        "accuracy": calculate_accuracy(y_true, y_pred),
        "total_errors": len(errors),
        "per_label_metrics": per_label,
        "confusion_matrix": confusion,
        "predictions": predictions,
        "missing_to_incorrect": confusion[EvaluationLabel.MISSING_KEY_CONCEPT.value][EvaluationLabel.INCORRECT.value],
        "incorrect_to_missing": confusion[EvaluationLabel.INCORRECT.value][EvaluationLabel.MISSING_KEY_CONCEPT.value],
        "errors_by_topic": Counter(error["topic"] for error in errors),
        "errors_by_rule": Counter(error["final_decision_rule"] for error in errors),
    }


def compare_candidates(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
) -> dict[str, dict]:
    """Return metrics for the control and the narrow candidate."""
    comparison = {}
    for candidate, policy in CANDIDATES.items():
        comparison[candidate] = {
            "candidate": candidate,
            "policy": policy,
            **evaluate_candidate_rows(rows, policy, semantic_evaluator),
        }
    return comparison


def candidate_passes_gates(metrics: dict, semantic_available: bool) -> bool:
    """Return whether the candidate passes Step 28 promotion gates."""
    per_label = metrics["per_label_metrics"]
    return (
        semantic_available
        and metrics["accuracy"] >= 0.575
        and metrics["total_errors"] <= 102
        and per_label[EvaluationLabel.CORRECT.value]["f1"] >= 0.70
        and per_label[EvaluationLabel.MISCONCEPTION.value]["f1"] >= 0.90
        and per_label[EvaluationLabel.OFF_TOPIC.value]["f1"] >= 0.84
        and per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]["f1"] > 0.097
        and per_label[EvaluationLabel.INCORRECT.value]["f1"] >= 0.38
        and per_label[EvaluationLabel.PARTIALLY_CORRECT.value]["f1"] >= 0.25
        and metrics["missing_to_incorrect"] < 29
        and metrics["incorrect_to_missing"] <= 7
    )


def write_comparison_outputs(
    comparison: dict[str, dict],
    semantic_available: bool,
    comparison_path: Path = COMPARISON_PATH,
    error_summary_path: Path = ERROR_SUMMARY_PATH,
) -> dict[str, Path]:
    """Write comparison and error summary CSV outputs."""
    comparison_path.parent.mkdir(parents=True, exist_ok=True)
    comparison_fields = [
        "candidate",
        "policy",
        "accuracy",
        "total_errors",
        "missing_key_concept_precision",
        "missing_key_concept_recall",
        "missing_key_concept_f1",
        "incorrect_precision",
        "incorrect_recall",
        "incorrect_f1",
        "correct_f1",
        "misconception_f1",
        "off_topic_f1",
        "partially_correct_f1",
        "missing_key_concept_to_incorrect",
        "incorrect_to_missing_key_concept",
        "passes_promotion_gates",
    ]
    with comparison_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=comparison_fields)
        writer.writeheader()
        for metrics in comparison.values():
            per_label = metrics["per_label_metrics"]
            writer.writerow(
                {
                    "candidate": metrics["candidate"],
                    "policy": metrics["policy"],
                    "accuracy": f"{metrics['accuracy']:.3f}",
                    "total_errors": metrics["total_errors"],
                    "missing_key_concept_precision": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['precision']:.3f}",
                    "missing_key_concept_recall": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['recall']:.3f}",
                    "missing_key_concept_f1": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f}",
                    "incorrect_precision": f"{per_label[EvaluationLabel.INCORRECT.value]['precision']:.3f}",
                    "incorrect_recall": f"{per_label[EvaluationLabel.INCORRECT.value]['recall']:.3f}",
                    "incorrect_f1": f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f}",
                    "correct_f1": f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f}",
                    "misconception_f1": f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f}",
                    "off_topic_f1": f"{per_label[EvaluationLabel.OFF_TOPIC.value]['f1']:.3f}",
                    "partially_correct_f1": f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f}",
                    "missing_key_concept_to_incorrect": metrics["missing_to_incorrect"],
                    "incorrect_to_missing_key_concept": metrics["incorrect_to_missing"],
                    "passes_promotion_gates": str(candidate_passes_gates(metrics, semantic_available)).lower(),
                }
            )

    error_fields = [
        "candidate",
        "confusion_matrix",
        "errors_by_topic",
        "errors_by_final_decision_rule",
    ]
    with error_summary_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=error_fields)
        writer.writeheader()
        for metrics in comparison.values():
            matrix_text = []
            for expected in BASELINE_LABELS:
                counts = "|".join(
                    f"{predicted}:{metrics['confusion_matrix'][expected].get(predicted, 0)}"
                    for predicted in BASELINE_LABELS
                )
                matrix_text.append(f"{expected}->{counts}")
            writer.writerow(
                {
                    "candidate": metrics["candidate"],
                    "confusion_matrix": "; ".join(matrix_text),
                    "errors_by_topic": "; ".join(
                        f"{topic}:{count}" for topic, count in metrics["errors_by_topic"].most_common()
                    ),
                    "errors_by_final_decision_rule": "; ".join(
                        f"{rule}:{count}" for rule, count in metrics["errors_by_rule"].most_common()
                    ),
                }
            )
    return {"comparison": comparison_path, "error_summary": error_summary_path}


def format_report(comparison: dict[str, dict], semantic_available: bool) -> str:
    """Return a readable comparison report."""
    lines = [
        "Missing-vs-Incorrect Boundary Comparison",
        f"Semantic available: {str(semantic_available).lower()}",
        (
            "candidate,accuracy,total_errors,MISSING_KEY_CONCEPT_F1,"
            "MISSING_KEY_CONCEPT_recall,MISSING_KEY_CONCEPT_precision,"
            "INCORRECT_F1,INCORRECT_recall,INCORRECT_precision,"
            "MISSING_KEY_CONCEPT_to_INCORRECT,INCORRECT_to_MISSING_KEY_CONCEPT,"
            "CORRECT_F1,MISCONCEPTION_F1,OFF_TOPIC_F1,PARTIALLY_CORRECT_F1,passes_gates"
        ),
    ]
    for metrics in comparison.values():
        per_label = metrics["per_label_metrics"]
        lines.append(
            f"{metrics['candidate']},"
            f"{metrics['accuracy']:.3f},"
            f"{metrics['total_errors']},"
            f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f},"
            f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['recall']:.3f},"
            f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['precision']:.3f},"
            f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f},"
            f"{per_label[EvaluationLabel.INCORRECT.value]['recall']:.3f},"
            f"{per_label[EvaluationLabel.INCORRECT.value]['precision']:.3f},"
            f"{metrics['missing_to_incorrect']},"
            f"{metrics['incorrect_to_missing']},"
            f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f},"
            f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f},"
            f"{per_label[EvaluationLabel.OFF_TOPIC.value]['f1']:.3f},"
            f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f},"
            f"{str(candidate_passes_gates(metrics, semantic_available)).lower()}"
        )
    return "\n".join(lines)


def main() -> int:
    rows = load_dataset(DEFAULT_DATASET_PATH)
    semantic_evaluator = _semantic_evaluator_for_run()
    semantic_available = semantic_evaluator is not None
    comparison = compare_candidates(rows, semantic_evaluator)
    outputs = write_comparison_outputs(comparison, semantic_available)
    print(format_report(comparison, semantic_available))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
