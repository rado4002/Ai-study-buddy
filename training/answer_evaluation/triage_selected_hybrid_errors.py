"""Triage residual errors from the selected hybrid evaluator."""

import csv
from collections import Counter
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
TRIAGE_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "selected_hybrid_triage"

CAUSE_CATEGORIES = [
    "concept_alias_gap",
    "weak_key_concept_metadata",
    "missing_concept_logic_too_aggressive",
    "off_topic_guard_too_aggressive",
    "off_topic_guard_too_weak",
    "partial_missing_boundary_ambiguous",
    "partial_incorrect_boundary_ambiguous",
    "misconception_pattern_gap",
    "misconception_pattern_too_broad",
    "semantic_guard_too_strong",
    "semantic_signal_insufficient",
    "dataset_label_review_needed",
    "classifier_likely_needed",
]

RULE_FIXABLE_CAUSES = {
    "concept_alias_gap",
    "missing_concept_logic_too_aggressive",
    "off_topic_guard_too_aggressive",
    "off_topic_guard_too_weak",
    "misconception_pattern_gap",
    "misconception_pattern_too_broad",
    "semantic_guard_too_strong",
}
DATASET_REVIEW_CAUSES = {
    "weak_key_concept_metadata",
    "partial_missing_boundary_ambiguous",
    "partial_incorrect_boundary_ambiguous",
    "dataset_label_review_needed",
}
CLASSIFIER_NEEDED_CAUSES = {
    "semantic_signal_insufficient",
    "classifier_likely_needed",
}

PREDICTION_FIELDNAMES = [
    "id",
    "topic",
    "question",
    "reference_answer",
    "student_answer",
    "expected_label",
    "predicted_label",
    "correct_or_wrong",
    "policy_name",
    "semantic_similarity",
    "semantic_baseline_label",
    "lexical_similarity",
    "concept_coverage_ratio",
    "present_concepts",
    "missing_concepts",
    "misconception_detected",
    "misconception_pattern_or_reason",
    "final_decision_rule",
    "decision_explanation",
]

TRIAGE_FIELDNAMES = [
    *PREDICTION_FIELDNAMES,
    "primary_cause",
    "secondary_cause",
    "evidence",
    "suggested_action",
    "rule_fixable",
    "dataset_review_needed",
    "classifier_needed",
]

BOUNDARY_PAIRS = {
    (EvaluationLabel.CORRECT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
    (EvaluationLabel.CORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
    (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
    (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.INCORRECT.value),
    (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
    (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.INCORRECT.value),
}


def _join(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def _float_value(value: str) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _semantic_evaluator_for_run() -> SimilarityAnswerEvaluator | None:
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if semantic_model_available(semantic_evaluator):
        return semantic_evaluator
    return None


def build_prediction_rows(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
) -> list[dict[str, str]]:
    """Evaluate rows and return CSV-ready trace rows."""
    predictions = []
    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            semantic_similarity_evaluator=semantic_evaluator,
        )
        trace = evaluator.evaluate_with_trace(build_input(row))
        expected = row["label"]
        predicted = trace.result.label.value
        predictions.append(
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
                "semantic_similarity": (
                    f"{trace.semantic_similarity:.4f}" if trace.semantic_similarity is not None else ""
                ),
                "semantic_baseline_label": (
                    trace.semantic_baseline_label.value if trace.semantic_baseline_label else ""
                ),
                "lexical_similarity": f"{trace.similarity:.4f}",
                "concept_coverage_ratio": f"{trace.concept_coverage_ratio:.4f}",
                "present_concepts": _join(trace.present_concepts),
                "missing_concepts": _join(trace.missing_concepts),
                "misconception_detected": str(trace.misconception_detected).lower(),
                "misconception_pattern_or_reason": (
                    trace.misconception_matched_pattern
                    or trace.misconception_reason
                    or trace.misconception_name
                    or ""
                ),
                "final_decision_rule": trace.final_decision_rule_fired,
                "decision_explanation": trace.decision_explanation,
            }
        )
    return predictions


def _suggested_action(primary_cause: str) -> str:
    actions = {
        "concept_alias_gap": "Add reusable concept aliases or semantic concept matching.",
        "weak_key_concept_metadata": "Review key_concepts and missing_concepts metadata for the row/topic.",
        "missing_concept_logic_too_aggressive": "Tighten missing-concept rule or require stronger concept evidence.",
        "off_topic_guard_too_aggressive": "Review off-topic arbitration for related but incomplete answers.",
        "off_topic_guard_too_weak": "Strengthen off-topic separation for unrelated answers.",
        "partial_missing_boundary_ambiguous": "Review label boundary between partial and missing-key concept.",
        "partial_incorrect_boundary_ambiguous": "Review label boundary between partial and incorrect.",
        "misconception_pattern_gap": "Add high-confidence misconception pattern only if reusable.",
        "misconception_pattern_too_broad": "Narrow the matched misconception pattern.",
        "semantic_guard_too_strong": "Constrain semantic guard so it cannot override stronger diagnostic evidence.",
        "semantic_signal_insufficient": "Use richer features beyond pairwise semantic similarity.",
        "dataset_label_review_needed": "Send row for human dataset review.",
        "classifier_likely_needed": "Use hybrid trace features in a future classifier design.",
    }
    return actions[primary_cause]


def classify_error(row: dict[str, str]) -> dict[str, str]:
    """Assign one primary cause and optional secondary cause to an error row."""
    expected = row["expected_label"]
    predicted = row["predicted_label"]
    semantic_label = row.get("semantic_baseline_label", "")
    semantic_similarity = _float_value(row.get("semantic_similarity", ""))
    lexical_similarity = _float_value(row.get("lexical_similarity", ""))
    coverage = _float_value(row.get("concept_coverage_ratio", "")) or 0.0
    present = bool(row.get("present_concepts", ""))
    misconception_detected = row.get("misconception_detected", "") == "true"

    primary = "classifier_likely_needed"
    secondary = ""
    evidence = "Error does not match a simpler deterministic bucket."

    if predicted == EvaluationLabel.OFF_TOPIC.value and expected != EvaluationLabel.OFF_TOPIC.value:
        primary = "off_topic_guard_too_aggressive"
        if coverage == 0.0 and expected in {
            EvaluationLabel.CORRECT.value,
            EvaluationLabel.PARTIALLY_CORRECT.value,
            EvaluationLabel.MISSING_KEY_CONCEPT.value,
        }:
            secondary = "concept_alias_gap"
        evidence = (
            f"Expected {expected} but OFF_TOPIC fired with lexical={lexical_similarity}, "
            f"semantic={semantic_similarity}, coverage={coverage:.4f}."
        )
    elif expected == EvaluationLabel.OFF_TOPIC.value and predicted != EvaluationLabel.OFF_TOPIC.value:
        primary = "off_topic_guard_too_weak"
        evidence = f"Expected OFF_TOPIC but predicted {predicted}."
    elif expected == EvaluationLabel.MISCONCEPTION.value and predicted != EvaluationLabel.MISCONCEPTION.value:
        primary = "misconception_pattern_gap"
        if semantic_label == EvaluationLabel.CORRECT.value:
            secondary = "semantic_guard_too_strong"
        evidence = "Expected misconception but no high-confidence misconception diagnosis was selected."
    elif predicted == EvaluationLabel.MISCONCEPTION.value and expected != EvaluationLabel.MISCONCEPTION.value:
        primary = "misconception_pattern_too_broad"
        evidence = f"Misconception pattern fired for expected {expected}."
    elif predicted == EvaluationLabel.MISSING_KEY_CONCEPT.value and expected != EvaluationLabel.MISSING_KEY_CONCEPT.value:
        primary = "missing_concept_logic_too_aggressive"
        if expected == EvaluationLabel.CORRECT.value and semantic_similarity and semantic_similarity >= 0.75:
            secondary = "concept_alias_gap"
        evidence = f"Predicted MISSING_KEY_CONCEPT for expected {expected} with coverage={coverage:.4f}."
    elif expected == EvaluationLabel.MISSING_KEY_CONCEPT.value and predicted != EvaluationLabel.MISSING_KEY_CONCEPT.value:
        if predicted == EvaluationLabel.PARTIALLY_CORRECT.value:
            primary = "partial_missing_boundary_ambiguous"
            evidence = "Missing-key-concept row was close enough to be labeled partial."
        elif coverage == 0.0:
            primary = "concept_alias_gap"
            secondary = "weak_key_concept_metadata"
            evidence = "Expected missing-key-concept row had zero detected concept coverage."
        else:
            primary = "semantic_signal_insufficient"
            evidence = f"Expected missing-key-concept but predicted {predicted} despite some trace evidence."
    elif expected == EvaluationLabel.PARTIALLY_CORRECT.value and predicted == EvaluationLabel.MISSING_KEY_CONCEPT.value:
        primary = "partial_missing_boundary_ambiguous"
        evidence = "Partial answer and missing-key-concept boundary is unclear for this row."
    elif expected == EvaluationLabel.PARTIALLY_CORRECT.value and predicted == EvaluationLabel.INCORRECT.value:
        primary = "partial_incorrect_boundary_ambiguous"
        evidence = "Partial answer was treated as incorrect."
    elif expected == EvaluationLabel.PARTIALLY_CORRECT.value and predicted == EvaluationLabel.CORRECT.value:
        primary = "semantic_guard_too_strong"
        evidence = "Semantic correct guard promoted a partial answer to correct."
    elif expected == EvaluationLabel.CORRECT.value and predicted != EvaluationLabel.CORRECT.value:
        if coverage < 0.66:
            primary = "concept_alias_gap"
            evidence = "Correct answer was downgraded with incomplete concept coverage."
        elif semantic_label != EvaluationLabel.CORRECT.value:
            primary = "semantic_signal_insufficient"
            evidence = "Semantic signal did not clearly identify the correct paraphrase."
        else:
            primary = "classifier_likely_needed"
            evidence = "Correct answer was downgraded despite useful semantic/concept signals."
    elif expected == EvaluationLabel.INCORRECT.value and predicted in {
        EvaluationLabel.CORRECT.value,
        EvaluationLabel.PARTIALLY_CORRECT.value,
    }:
        primary = "semantic_guard_too_strong"
        evidence = f"Incorrect answer was promoted to {predicted}."
    elif expected == EvaluationLabel.INCORRECT.value and predicted == EvaluationLabel.MISSING_KEY_CONCEPT.value:
        primary = "missing_concept_logic_too_aggressive"
        evidence = "Incorrect answer had weak concept overlap and became missing-key-concept."
    elif semantic_similarity is not None and 0.45 <= semantic_similarity <= 0.75:
        primary = "semantic_signal_insufficient"
        evidence = "Semantic similarity is in a middle range that does not separate labels reliably."
    elif not misconception_detected and expected in {
        EvaluationLabel.MISSING_KEY_CONCEPT.value,
        EvaluationLabel.PARTIALLY_CORRECT.value,
    } and not present:
        primary = "weak_key_concept_metadata"
        evidence = "Expected learning-state row has no detected concept evidence."

    if primary not in CAUSE_CATEGORIES:
        primary = "classifier_likely_needed"

    return {
        "primary_cause": primary,
        "secondary_cause": secondary,
        "evidence": evidence,
        "suggested_action": _suggested_action(primary),
        "rule_fixable": "yes" if primary in RULE_FIXABLE_CAUSES else "no",
        "dataset_review_needed": "yes" if primary in DATASET_REVIEW_CAUSES else "no",
        "classifier_needed": "yes" if primary in CLASSIFIER_NEEDED_CAUSES else "no",
    }


def build_triage_rows(predictions: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return triage rows for every incorrect prediction."""
    rows = []
    for prediction in predictions:
        if prediction["correct_or_wrong"] != "wrong":
            continue
        rows.append({**prediction, **classify_error(prediction)})
    return rows


def boundary_confusions(predictions: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return boundary-related prediction errors."""
    rows = []
    for row in predictions:
        if row["correct_or_wrong"] != "wrong":
            continue
        pair = (row["expected_label"], row["predicted_label"])
        if pair in BOUNDARY_PAIRS or (
            row["predicted_label"] == EvaluationLabel.OFF_TOPIC.value
            and row["expected_label"] != EvaluationLabel.OFF_TOPIC.value
        ):
            rows.append(row)
    return rows


def filter_outputs(predictions: list[dict[str, str]], triage_rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """Return named CSV output row groups."""
    errors = [row for row in predictions if row["correct_or_wrong"] == "wrong"]
    return {
        "selected_hybrid_predictions.csv": predictions,
        "selected_hybrid_errors.csv": errors,
        "boundary_confusions.csv": boundary_confusions(predictions),
        "false_offtopic_related_answers.csv": [
            row
            for row in errors
            if row["predicted_label"] == EvaluationLabel.OFF_TOPIC.value
            and row["expected_label"] != EvaluationLabel.OFF_TOPIC.value
        ],
        "missing_concept_failures.csv": [
            row
            for row in errors
            if EvaluationLabel.MISSING_KEY_CONCEPT.value
            in {row["expected_label"], row["predicted_label"]}
        ],
        "partial_correct_failures.csv": [
            row
            for row in errors
            if EvaluationLabel.PARTIALLY_CORRECT.value
            in {row["expected_label"], row["predicted_label"]}
        ],
        "correct_paraphrase_failures.csv": [
            row
            for row in errors
            if row["expected_label"] == EvaluationLabel.CORRECT.value
        ],
        "triage_action_candidates.csv": triage_rows,
    }


def write_outputs(
    predictions: list[dict[str, str]],
    triage_rows: list[dict[str, str]],
    output_dir: Path = TRIAGE_DIR,
) -> dict[str, Path]:
    """Write all triage CSV outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for filename, rows in filter_outputs(predictions, triage_rows).items():
        path = output_dir / filename
        fieldnames = TRIAGE_FIELDNAMES if filename == "triage_action_candidates.csv" else PREDICTION_FIELDNAMES
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        outputs[filename] = path
    return outputs


def metrics_from_predictions(predictions: list[dict[str, str]]) -> dict:
    """Return standard metrics from prediction rows."""
    y_true = [row["expected_label"] for row in predictions]
    y_pred = [row["predicted_label"] for row in predictions]
    return {
        "total_examples": len(predictions),
        "accuracy": calculate_accuracy(y_true, y_pred),
        "per_label_metrics": calculate_per_label_metrics(y_true, y_pred, BASELINE_LABELS),
        "confusion_matrix": calculate_confusion_matrix(y_true, y_pred, BASELINE_LABELS),
        "y_true": y_true,
        "y_pred": y_pred,
    }


def summarize_triage(predictions: list[dict[str, str]], triage_rows: list[dict[str, str]]) -> dict:
    """Return counters and focused counts for reporting."""
    errors = [row for row in predictions if row["correct_or_wrong"] == "wrong"]
    confused_pairs = Counter((row["expected_label"], row["predicted_label"]) for row in errors)
    cause_counts = Counter(row["primary_cause"] for row in triage_rows)
    return {
        "total_errors": len(errors),
        "top_confused_pairs": confused_pairs,
        "errors_by_topic": Counter(row["topic"] for row in errors),
        "errors_by_expected_label": Counter(row["expected_label"] for row in errors),
        "errors_by_predicted_label": Counter(row["predicted_label"] for row in errors),
        "errors_by_final_decision_rule": Counter(row["final_decision_rule"] for row in errors),
        "cause_counts": cause_counts,
        "false_offtopic_count": sum(
            1
            for row in errors
            if row["predicted_label"] == EvaluationLabel.OFF_TOPIC.value
            and row["expected_label"] != EvaluationLabel.OFF_TOPIC.value
        ),
        "missing_concept_failure_count": sum(
            1
            for row in errors
            if EvaluationLabel.MISSING_KEY_CONCEPT.value
            in {row["expected_label"], row["predicted_label"]}
        ),
        "partial_correct_failure_count": sum(
            1
            for row in errors
            if EvaluationLabel.PARTIALLY_CORRECT.value
            in {row["expected_label"], row["predicted_label"]}
        ),
        "correct_paraphrase_failure_count": sum(
            1 for row in errors if row["expected_label"] == EvaluationLabel.CORRECT.value
        ),
    }


def recommendation_from_causes(cause_counts: Counter) -> tuple[str, str]:
    """Return evidence-based Step 22 recommendation."""
    rule_count = sum(cause_counts[cause] for cause in RULE_FIXABLE_CAUSES)
    dataset_count = sum(cause_counts[cause] for cause in DATASET_REVIEW_CAUSES)
    classifier_count = sum(cause_counts[cause] for cause in CLASSIFIER_NEEDED_CAUSES)
    total = rule_count + dataset_count + classifier_count
    if total == 0:
        return "Step 22B", "No classified errors were found; review dataset and metrics before changing rules."

    counts = {
        "Step 22A": rule_count,
        "Step 22B": dataset_count,
        "Step 22C": classifier_count,
    }
    top_step, top_count = max(counts.items(), key=lambda item: item[1])
    if top_count / total >= 0.6:
        reasons = {
            "Step 22A": "Most errors are rule-fixable, so targeted hybrid refinement is the next best step.",
            "Step 22B": "Most errors indicate metadata or label-boundary review, so dataset cleanup should come next.",
            "Step 22C": "Most errors require learned semantic patterns, so embedding-classifier design should come next.",
        }
        return top_step, reasons[top_step]
    return (
        "Step 22D",
        "Errors are mixed across rule-fixable and classifier-needed buckets; use hybrid trace features in a classifier plan.",
    )


def _format_counter(title: str, counter: Counter, limit: int = 10) -> list[str]:
    lines = [title]
    if not counter:
        return [title, "none"]
    for key, count in counter.most_common(limit):
        label = " -> ".join(key) if isinstance(key, tuple) else str(key)
        lines.append(f"{label}: {count}")
    return lines


def format_triage_report(predictions: list[dict[str, str]], triage_rows: list[dict[str, str]]) -> str:
    """Return a readable triage report."""
    metrics = metrics_from_predictions(predictions)
    summary = summarize_triage(predictions, triage_rows)
    recommendation, recommendation_reason = recommendation_from_causes(summary["cause_counts"])
    lines = [
        "Selected Hybrid Residual Error Triage",
        f"Total rows: {metrics['total_examples']}",
        f"Total errors: {summary['total_errors']}",
        f"Accuracy: {metrics['accuracy']:.3f}",
        "",
        "Per-label metrics:",
        "label,precision,recall,f1",
    ]
    for label in BASELINE_LABELS:
        label_metrics = metrics["per_label_metrics"][label]
        lines.append(
            f"{label},{label_metrics['precision']:.3f},"
            f"{label_metrics['recall']:.3f},{label_metrics['f1']:.3f}"
        )

    lines.extend(["", "Confusion matrix:", "expected\\predicted," + ",".join(BASELINE_LABELS)])
    matrix = metrics["confusion_matrix"]
    for expected in BASELINE_LABELS:
        counts = ",".join(str(matrix[expected].get(predicted, 0)) for predicted in BASELINE_LABELS)
        lines.append(f"{expected},{counts}")

    lines.extend(["", *_format_counter("Top confused label pairs:", summary["top_confused_pairs"])])
    lines.extend(["", *_format_counter("Errors by topic:", summary["errors_by_topic"])])
    lines.extend(["", *_format_counter("Errors by expected label:", summary["errors_by_expected_label"])])
    lines.extend(["", *_format_counter("Errors by predicted label:", summary["errors_by_predicted_label"])])
    lines.extend(["", *_format_counter("Errors by final decision rule:", summary["errors_by_final_decision_rule"])])
    lines.extend(["", *_format_counter("Cause category counts:", summary["cause_counts"], limit=len(CAUSE_CATEGORIES))])
    lines.extend(
        [
            "",
            f"False OFF_TOPIC related answers: {summary['false_offtopic_count']}",
            f"Missing concept failures: {summary['missing_concept_failure_count']}",
            f"Partial correct failures: {summary['partial_correct_failure_count']}",
            f"Correct paraphrase failures: {summary['correct_paraphrase_failure_count']}",
            "",
            f"Recommended next step: {recommendation}",
            recommendation_reason,
        ]
    )
    return "\n".join(lines)


def main() -> int:
    rows = load_dataset(DATASET_PATH)
    semantic_evaluator = _semantic_evaluator_for_run()
    predictions = build_prediction_rows(rows, semantic_evaluator)
    triage_rows = build_triage_rows(predictions)
    outputs = write_outputs(predictions, triage_rows)
    print(format_triage_report(predictions, triage_rows))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
