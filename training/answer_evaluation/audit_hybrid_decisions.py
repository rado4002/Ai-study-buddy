"""Audit refined HybridAnswerEvaluator decisions on the v2 dataset."""

import csv
from collections import Counter, defaultdict
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.hybrid_evaluator import HybridAnswerEvaluator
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


DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "cs_short_answer_dataset_v2.csv"
)
ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis"

TRACE_FIELDNAMES = [
    "id",
    "topic",
    "question",
    "reference_answer",
    "student_answer",
    "expected_label",
    "predicted_label",
    "correct_or_wrong",
    "policy_name",
    "similarity",
    "semantic_similarity",
    "semantic_baseline_label",
    "concept_coverage_ratio",
    "present_concepts",
    "missing_concepts",
    "misconception_detected",
    "misconception_name",
    "misconception_reason",
    "misconception_matched_pattern",
    "final_decision_rule_fired",
    "decision_explanation",
]


def _join(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def build_trace_rows(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
) -> list[dict[str, str]]:
    """Return detailed decision trace rows for HybridAnswerEvaluator."""
    traces: list[dict[str, str]] = []

    for row in rows:
        input_data = build_input(row)
        evaluator = HybridAnswerEvaluator(key_concepts=row.get("key_concepts"))
        if semantic_evaluator is not None:
            evaluator = HybridAnswerEvaluator(
                key_concepts=row.get("key_concepts"),
                semantic_similarity_evaluator=semantic_evaluator,
            )
        trace = evaluator.evaluate_with_trace(input_data)

        expected = row["label"]
        predicted = trace.result.label.value
        traces.append(
            {
                "id": row["id"],
                "topic": row.get("topic", ""),
                "question": row["question"],
                "reference_answer": row["reference_answer"],
                "student_answer": row["student_answer"],
                "expected_label": expected,
                "predicted_label": predicted,
                "correct_or_wrong": "correct" if expected == predicted else "wrong",
                "policy_name": trace.policy_name,
                "similarity": f"{trace.similarity:.4f}",
                "semantic_similarity": (
                    f"{trace.semantic_similarity:.4f}" if trace.semantic_similarity is not None else ""
                ),
                "semantic_baseline_label": (
                    trace.semantic_baseline_label.value if trace.semantic_baseline_label else ""
                ),
                "concept_coverage_ratio": f"{trace.concept_coverage_ratio:.4f}",
                "present_concepts": _join(trace.present_concepts),
                "missing_concepts": _join(trace.missing_concepts),
                "misconception_detected": str(trace.misconception_detected).lower(),
                "misconception_name": trace.misconception_name or "",
                "misconception_reason": trace.misconception_reason or "",
                "misconception_matched_pattern": trace.misconception_matched_pattern or "",
                "final_decision_rule_fired": trace.final_decision_rule_fired,
                "decision_explanation": trace.decision_explanation,
            }
        )

    return traces


def metrics_from_traces(traces: list[dict[str, str]]) -> dict:
    y_true = [trace["expected_label"] for trace in traces]
    y_pred = [trace["predicted_label"] for trace in traces]
    return {
        "total_examples": len(traces),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS),
        "confusion_matrix": calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS),
    }


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=TRACE_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def export_audit_csvs(traces: list[dict[str, str]], output_dir: Path = ANALYSIS_DIR) -> dict[str, Path]:
    errors = [trace for trace in traces if trace["correct_or_wrong"] == "wrong"]
    outputs = {
        "trace": output_dir / "hybrid_decision_trace_v2.csv",
        "errors": output_dir / "hybrid_errors_v2.csv",
        "false_missing_key_concept": output_dir / "false_missing_key_concept_predictions.csv",
        "missed_missing_key_concept": output_dir / "missed_missing_key_concept_rows.csv",
        "false_misconception": output_dir / "false_misconception_predictions.csv",
        "missed_misconception": output_dir / "missed_misconception_rows.csv",
        "correct_downgraded": output_dir / "correct_answers_downgraded.csv",
        "off_topic_not_detected": output_dir / "off_topic_not_detected.csv",
    }
    write_csv(outputs["trace"], traces)
    write_csv(outputs["errors"], errors)
    write_csv(
        outputs["false_missing_key_concept"],
        [
            trace
            for trace in traces
            if trace["predicted_label"] == EvaluationLabel.MISSING_KEY_CONCEPT.value
            and trace["expected_label"] != EvaluationLabel.MISSING_KEY_CONCEPT.value
        ],
    )
    write_csv(
        outputs["missed_missing_key_concept"],
        [
            trace
            for trace in traces
            if trace["expected_label"] == EvaluationLabel.MISSING_KEY_CONCEPT.value
            and trace["predicted_label"] != EvaluationLabel.MISSING_KEY_CONCEPT.value
        ],
    )
    write_csv(
        outputs["false_misconception"],
        [
            trace
            for trace in traces
            if trace["predicted_label"] == EvaluationLabel.MISCONCEPTION.value
            and trace["expected_label"] != EvaluationLabel.MISCONCEPTION.value
        ],
    )
    write_csv(
        outputs["missed_misconception"],
        [
            trace
            for trace in traces
            if trace["expected_label"] == EvaluationLabel.MISCONCEPTION.value
            and trace["predicted_label"] != EvaluationLabel.MISCONCEPTION.value
        ],
    )
    write_csv(
        outputs["correct_downgraded"],
        [
            trace
            for trace in traces
            if trace["expected_label"] == EvaluationLabel.CORRECT.value
            and trace["predicted_label"] != EvaluationLabel.CORRECT.value
        ],
    )
    write_csv(
        outputs["off_topic_not_detected"],
        [
            trace
            for trace in traces
            if trace["expected_label"] == EvaluationLabel.OFF_TOPIC.value
            and trace["predicted_label"] != EvaluationLabel.OFF_TOPIC.value
        ],
    )
    return outputs


def summarize_traces(traces: list[dict[str, str]]) -> dict:
    errors = [trace for trace in traces if trace["correct_or_wrong"] == "wrong"]
    confused_pairs = Counter(
        (trace["expected_label"], trace["predicted_label"]) for trace in errors
    )
    errors_by_topic = Counter(trace["topic"] for trace in errors)
    errors_by_rule = Counter(trace["final_decision_rule_fired"] for trace in errors)
    false_positives = Counter(trace["predicted_label"] for trace in errors)
    false_negatives = Counter(trace["expected_label"] for trace in errors)

    rule_breakdown = {}
    for rule in BASELINE_LABELS:
        rule_rows = [trace for trace in traces if trace["final_decision_rule_fired"] == rule]
        rule_errors = [trace for trace in rule_rows if trace["correct_or_wrong"] == "wrong"]
        rule_breakdown[rule] = {
            "total": len(rule_rows),
            "correct": len(rule_rows) - len(rule_errors),
            "false_positives": len(rule_errors),
            "wrong_expected_labels": Counter(trace["expected_label"] for trace in rule_errors),
        }

    return {
        "confused_pairs": confused_pairs,
        "errors_by_topic": errors_by_topic,
        "errors_by_rule": errors_by_rule,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "rule_breakdown": rule_breakdown,
    }


def _format_counter(title: str, counter: Counter, limit: int = 10) -> list[str]:
    lines = [title]
    if not counter:
        return [title, "none"]
    for key, count in counter.most_common(limit):
        if isinstance(key, tuple):
            label = " -> ".join(key)
        else:
            label = str(key)
        lines.append(f"{label}: {count}")
    return lines


def format_audit_report(traces: list[dict[str, str]]) -> str:
    metrics = metrics_from_traces(traces)
    summary = summarize_traces(traces)
    lines = [
        "Hybrid Decision Trace Audit",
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

    lines.extend(["", *_format_counter("Top confused label pairs:", summary["confused_pairs"])])
    lines.extend(["", *_format_counter("Errors by topic:", summary["errors_by_topic"])])
    lines.extend(["", *_format_counter("Errors by final decision rule fired:", summary["errors_by_rule"])])
    lines.extend(["", *_format_counter("False positives by predicted label:", summary["false_positives"])])
    lines.extend(["", *_format_counter("False negatives by expected label:", summary["false_negatives"])])

    lines.extend(["", "Decision rule breakdown:"])
    for rule, values in summary["rule_breakdown"].items():
        wrong_expected = ", ".join(
            f"{label}:{count}" for label, count in values["wrong_expected_labels"].most_common()
        ) or "none"
        lines.append(
            f"{rule}: total={values['total']}, correct={values['correct']}, "
            f"false_positives={values['false_positives']}, wrong_expected={wrong_expected}"
        )
    return "\n".join(lines)


def main() -> int:
    rows = load_dataset(DATASET_PATH)
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if not semantic_model_available(semantic_evaluator):
        semantic_evaluator = None
    traces = build_trace_rows(rows, semantic_evaluator)
    outputs = export_audit_csvs(traces)
    print(format_audit_report(traces))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
