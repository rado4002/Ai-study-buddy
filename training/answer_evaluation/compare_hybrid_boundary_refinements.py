"""Compare controlled hybrid boundary-refinement candidates."""

import argparse
import csv
from collections import Counter
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import (
    COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
    COMBINED_SEMANTIC_HYBRID_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    MISSING_CONCEPT_CONSERVATIVE_V2_POLICY,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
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
from training.answer_evaluation.triage_selected_hybrid_errors import (
    build_triage_rows,
    summarize_triage,
)


ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis"
COMPARISON_PATH = ANALYSIS_DIR / "hybrid_boundary_refinement_comparison.csv"
ERROR_SUMMARY_PATH = ANALYSIS_DIR / "hybrid_boundary_refinement_error_summary.csv"

CURRENT_BEST_CONTROL = "current_best_control"
BOUNDARY_REFINEMENT_CANDIDATES = [
    CURRENT_BEST_CONTROL,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    MISSING_CONCEPT_CONSERVATIVE_V2_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
]

CANDIDATE_TO_POLICY = {
    CURRENT_BEST_CONTROL: COMBINED_SEMANTIC_HYBRID_POLICY,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY: OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    MISSING_CONCEPT_CONSERVATIVE_V2_POLICY: MISSING_CONCEPT_CONSERVATIVE_V2_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY: CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY: MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    COMBINED_BOUNDARY_REFINEMENT_V2_POLICY: COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare hybrid boundary-refinement candidates.")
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
    """Evaluate one boundary-refinement candidate."""
    policy = CANDIDATE_TO_POLICY[candidate]
    prediction_rows = []
    y_true: list[str] = []
    y_pred: list[str] = []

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
        prediction_rows.append(
            {
                "id": row["id"],
                "topic": row.get("topic", ""),
                "expected_label": expected,
                "predicted_label": predicted,
                "correct_or_wrong": "correct" if expected == predicted else "wrong",
                "policy_name": trace.policy_name,
                "semantic_similarity": (
                    f"{trace.semantic_similarity:.4f}" if trace.semantic_similarity is not None else ""
                ),
                "semantic_baseline_label": (
                    trace.semantic_baseline_label.value if trace.semantic_baseline_label else ""
                ),
                "lexical_similarity": f"{trace.similarity:.4f}",
                "concept_coverage_ratio": f"{trace.concept_coverage_ratio:.4f}",
                "present_concepts": "; ".join(trace.present_concepts),
                "missing_concepts": "; ".join(trace.missing_concepts),
                "misconception_detected": str(trace.misconception_detected).lower(),
                "final_decision_rule": trace.final_decision_rule_fired,
                "decision_explanation": trace.decision_explanation,
            }
        )

    per_label = calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS)
    confusion = calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS)
    errors = [row for row in prediction_rows if row["correct_or_wrong"] == "wrong"]
    triage_rows = build_triage_rows(prediction_rows)
    cause_counts = summarize_triage(prediction_rows, triage_rows)["cause_counts"]

    return {
        "candidate": candidate,
        "policy": policy,
        "total_examples": len(rows),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": per_label,
        "confusion_matrix": confusion,
        "total_errors": len(errors),
        "top_confused_pairs": Counter((row["expected_label"], row["predicted_label"]) for row in errors),
        "cause_counts": cause_counts,
        "false_offtopic_related": sum(
            1
            for row in errors
            if row["predicted_label"] == EvaluationLabel.OFF_TOPIC.value
            and row["expected_label"] != EvaluationLabel.OFF_TOPIC.value
        ),
        "missing_key_concept_false_positive": sum(
            1
            for row in errors
            if row["predicted_label"] == EvaluationLabel.MISSING_KEY_CONCEPT.value
            and row["expected_label"] != EvaluationLabel.MISSING_KEY_CONCEPT.value
        ),
        "missing_key_concept_false_negative": sum(
            1
            for row in errors
            if row["expected_label"] == EvaluationLabel.MISSING_KEY_CONCEPT.value
            and row["predicted_label"] != EvaluationLabel.MISSING_KEY_CONCEPT.value
        ),
        "partially_correct_false_positive": sum(
            1
            for row in errors
            if row["predicted_label"] == EvaluationLabel.PARTIALLY_CORRECT.value
            and row["expected_label"] != EvaluationLabel.PARTIALLY_CORRECT.value
        ),
        "partially_correct_false_negative": sum(
            1
            for row in errors
            if row["expected_label"] == EvaluationLabel.PARTIALLY_CORRECT.value
            and row["predicted_label"] != EvaluationLabel.PARTIALLY_CORRECT.value
        ),
        "correct_downgraded": sum(
            1
            for row in errors
            if row["expected_label"] == EvaluationLabel.CORRECT.value
            and row["predicted_label"] != EvaluationLabel.CORRECT.value
        ),
        "misconception_to_incorrect": sum(
            1
            for row in errors
            if row["expected_label"] == EvaluationLabel.MISCONCEPTION.value
            and row["predicted_label"] == EvaluationLabel.INCORRECT.value
        ),
    }


def compare_candidates(rows: list[dict[str, str]]) -> dict:
    """Evaluate all boundary-refinement candidates."""
    semantic_evaluator = _semantic_evaluator_for_run()
    return {
        candidate: evaluate_candidate_rows(rows, candidate, semantic_evaluator)
        for candidate in BOUNDARY_REFINEMENT_CANDIDATES
    }


def _candidate_row(metrics: dict) -> dict[str, str]:
    per_label = metrics["per_label_metrics"]
    return {
        "candidate": metrics["candidate"],
        "policy": metrics["policy"],
        "accuracy": f"{metrics['accuracy']:.3f}",
        "correct_f1": f"{per_label[EvaluationLabel.CORRECT.value]['f1']:.3f}",
        "partially_correct_f1": f"{per_label[EvaluationLabel.PARTIALLY_CORRECT.value]['f1']:.3f}",
        "missing_key_concept_f1": f"{per_label[EvaluationLabel.MISSING_KEY_CONCEPT.value]['f1']:.3f}",
        "misconception_f1": f"{per_label[EvaluationLabel.MISCONCEPTION.value]['f1']:.3f}",
        "incorrect_f1": f"{per_label[EvaluationLabel.INCORRECT.value]['f1']:.3f}",
        "off_topic_f1": f"{per_label[EvaluationLabel.OFF_TOPIC.value]['f1']:.3f}",
    }


def _error_row(metrics: dict) -> dict[str, str]:
    return {
        "candidate": metrics["candidate"],
        "total_errors": str(metrics["total_errors"]),
        "false_offtopic_related": str(metrics["false_offtopic_related"]),
        "missing_key_concept_false_positive": str(metrics["missing_key_concept_false_positive"]),
        "missing_key_concept_false_negative": str(metrics["missing_key_concept_false_negative"]),
        "partially_correct_false_positive": str(metrics["partially_correct_false_positive"]),
        "partially_correct_false_negative": str(metrics["partially_correct_false_negative"]),
        "correct_downgraded": str(metrics["correct_downgraded"]),
        "misconception_to_incorrect": str(metrics["misconception_to_incorrect"]),
        "top_confused_pairs": "; ".join(
            f"{expected}->{predicted}:{count}"
            for (expected, predicted), count in metrics["top_confused_pairs"].most_common(5)
        ),
        "cause_counts": "; ".join(
            f"{cause}:{count}" for cause, count in metrics["cause_counts"].most_common()
        ),
    }


def write_comparison_csvs(comparison: dict, output_dir: Path = ANALYSIS_DIR) -> dict[str, Path]:
    """Write comparison and error-summary CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "hybrid_boundary_refinement_comparison.csv"
    error_path = output_dir / "hybrid_boundary_refinement_error_summary.csv"

    metric_rows = [_candidate_row(metrics) for metrics in comparison.values()]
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
    """Return readable candidate comparison report."""
    lines = [
        "Hybrid Boundary Refinement Comparison",
        "candidate,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_F1",
    ]
    for metrics in comparison.values():
        row = _candidate_row(metrics)
        lines.append(
            f"{row['candidate']},{row['accuracy']},{row['correct_f1']},"
            f"{row['partially_correct_f1']},{row['missing_key_concept_f1']},"
            f"{row['misconception_f1']},{row['incorrect_f1']},{row['off_topic_f1']}"
        )
    lines.extend(
        [
            "",
            "Focused errors:",
            "candidate,total_errors,false_OFF_TOPIC,MKC_false_positive,MKC_false_negative,PC_false_positive,PC_false_negative,correct_downgraded,MISCONCEPTION_to_INCORRECT",
        ]
    )
    for metrics in comparison.values():
        row = _error_row(metrics)
        lines.append(
            f"{row['candidate']},{row['total_errors']},{row['false_offtopic_related']},"
            f"{row['missing_key_concept_false_positive']},{row['missing_key_concept_false_negative']},"
            f"{row['partially_correct_false_positive']},{row['partially_correct_false_negative']},"
            f"{row['correct_downgraded']},{row['misconception_to_incorrect']}"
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
