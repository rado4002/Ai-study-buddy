"""Audit middle-label separation errors for the selected hybrid evaluator."""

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
from training.answer_evaluation.evaluate_baseline import load_dataset


DEFAULT_DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "cs_short_answer_dataset_v2.csv"
)
DEFAULT_OUTPUT_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "middle_label_audit"
)

MIDDLE_LABELS = {
    EvaluationLabel.PARTIALLY_CORRECT.value,
    EvaluationLabel.MISSING_KEY_CONCEPT.value,
    EvaluationLabel.INCORRECT.value,
}

ALLOWED_ACTIONS = {
    "refine_concept_metadata",
    "improve_partial_missing_rule",
    "improve_missing_incorrect_rule",
    "dataset_label_review",
    "likely_classifier_needed",
    "leave_as_known_limitation",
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
    "score",
    "key_concepts",
    "missing_concepts",
    "semantic_similarity",
    "semantic_baseline_label",
    "concept_coverage_ratio",
    "present_concepts",
    "missing_concepts_detected",
    "misconception_detected",
    "final_decision_rule",
    "decision_explanation",
    "feedback_hint",
]

ACTION_FIELDNAMES = [
    *PREDICTION_FIELDNAMES,
    "primary_action",
    "evidence",
    "suggested_next_step",
]


def _join(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def _float_value(value: str | None) -> float | None:
    try:
        return float(value) if value not in {None, ""} else None
    except ValueError:
        return None


def _semantic_evaluator_for_run() -> SimilarityAnswerEvaluator | None:
    semantic_evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    if semantic_model_available(semantic_evaluator):
        return semantic_evaluator
    return None


def build_middle_label_prediction_rows(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
) -> list[dict[str, str]]:
    """Evaluate rows and return trace rows involving middle labels."""
    prediction_rows = []
    for row in rows:
        evaluator = HybridAnswerEvaluator(
            key_concepts=row.get("key_concepts"),
            semantic_similarity_evaluator=semantic_evaluator,
        )
        trace = evaluator.evaluate_with_trace(build_input(row))
        expected = row["label"]
        predicted = trace.result.label.value
        if expected not in MIDDLE_LABELS and predicted not in MIDDLE_LABELS:
            continue

        prediction_rows.append(
            {
                "id": row["id"],
                "topic": row.get("topic", ""),
                "question": row["question"],
                "reference_answer": row["reference_answer"],
                "student_answer": row["student_answer"],
                "expected_label": expected,
                "predicted_label": predicted,
                "correct_or_wrong": "correct" if expected == predicted else "wrong",
                "score": f"{trace.result.score:.4f}",
                "key_concepts": row.get("key_concepts", ""),
                "missing_concepts": row.get("missing_concepts", ""),
                "semantic_similarity": (
                    f"{trace.semantic_similarity:.4f}" if trace.semantic_similarity is not None else ""
                ),
                "semantic_baseline_label": (
                    trace.semantic_baseline_label.value if trace.semantic_baseline_label else ""
                ),
                "concept_coverage_ratio": f"{trace.concept_coverage_ratio:.4f}",
                "present_concepts": _join(trace.present_concepts),
                "missing_concepts_detected": _join(trace.missing_concepts),
                "misconception_detected": str(trace.misconception_detected).lower(),
                "final_decision_rule": trace.final_decision_rule_fired,
                "decision_explanation": trace.decision_explanation,
                "feedback_hint": row.get("feedback_hint", ""),
            }
        )
    return prediction_rows


def _dataset_metadata_looks_ambiguous(row: dict[str, str]) -> bool:
    expected = row["expected_label"]
    key_concepts = row.get("key_concepts", "").strip()
    expected_missing = row.get("missing_concepts", "").strip()
    detected_missing = row.get("missing_concepts_detected", "").strip()
    coverage = _float_value(row.get("concept_coverage_ratio")) or 0.0
    semantic_similarity = _float_value(row.get("semantic_similarity"))

    if not key_concepts:
        return True
    if expected == EvaluationLabel.MISSING_KEY_CONCEPT.value and not expected_missing:
        return True
    if expected == EvaluationLabel.PARTIALLY_CORRECT.value and expected_missing:
        return True
    if expected == EvaluationLabel.MISSING_KEY_CONCEPT.value and coverage == 0.0:
        return True
    if expected == EvaluationLabel.INCORRECT.value and coverage >= 0.5:
        return True
    if expected in MIDDLE_LABELS and semantic_similarity is not None and 0.60 <= semantic_similarity <= 0.80:
        return True
    if expected_missing and detected_missing and expected_missing != detected_missing:
        return True
    return False


def assign_primary_action(row: dict[str, str]) -> dict[str, str]:
    """Assign one action to a middle-label error row."""
    expected = row["expected_label"]
    predicted = row["predicted_label"]
    pair = (expected, predicted)
    coverage = _float_value(row.get("concept_coverage_ratio")) or 0.0
    semantic_similarity = _float_value(row.get("semantic_similarity"))
    semantic_label = row.get("semantic_baseline_label", "")
    present = bool(row.get("present_concepts", ""))
    expected_missing = bool(row.get("missing_concepts", ""))
    detected_missing = bool(row.get("missing_concepts_detected", ""))

    action = "leave_as_known_limitation"
    evidence = "Middle-label error does not fit a clearer deterministic bucket."
    suggested = "Track as residual evaluation risk and avoid UI integration until reviewed."

    if _dataset_metadata_looks_ambiguous(row):
        action = "dataset_label_review"
        evidence = (
            "Dataset metadata or boundary evidence is ambiguous "
            f"(expected={expected}, predicted={predicted}, coverage={coverage:.4f}, "
            f"semantic={semantic_similarity})."
        )
        suggested = "Review label, key_concepts, missing_concepts, and feedback_hint for this row."
    if pair in {
        (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
        (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
    }:
        action = "improve_partial_missing_rule"
        evidence = "The error is directly on the PARTIALLY_CORRECT vs MISSING_KEY_CONCEPT boundary."
        suggested = "Define clearer rule evidence for partial answer coverage versus missing central concept."
    elif pair in {
        (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.INCORRECT.value),
        (EvaluationLabel.INCORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
    }:
        action = "improve_missing_incorrect_rule"
        evidence = "The error is directly on the MISSING_KEY_CONCEPT vs INCORRECT boundary."
        suggested = "Review when weak related semantic evidence should stay diagnostic instead of becoming incorrect."
    elif pair in {
        (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.INCORRECT.value),
        (EvaluationLabel.INCORRECT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
    }:
        if coverage == 0.0 and expected == EvaluationLabel.PARTIALLY_CORRECT.value:
            action = "refine_concept_metadata"
            evidence = "Expected partial answer had zero detected concept coverage."
            suggested = "Review key_concepts or reusable concept wording before changing rules."
        elif semantic_similarity is not None and 0.45 <= semantic_similarity <= 0.75:
            action = "likely_classifier_needed"
            evidence = "Partial vs incorrect split depends on medium semantic similarity without decisive concept evidence."
            suggested = "Defer broad rule changes; consider classifier features after metadata review."
        else:
            action = "improve_missing_incorrect_rule"
            evidence = "Partial/incorrect error overlaps with the weak-related-answer boundary."
            suggested = "Review whether current INCORRECT fallback is too broad for related partial answers."
    elif predicted in {
        EvaluationLabel.CORRECT.value,
        EvaluationLabel.OFF_TOPIC.value,
    } or expected in {
        EvaluationLabel.CORRECT.value,
        EvaluationLabel.OFF_TOPIC.value,
        EvaluationLabel.MISCONCEPTION.value,
    }:
        action = "leave_as_known_limitation"
        evidence = f"Row is included because one side is a middle label, but confusion is {expected} -> {predicted}."
        suggested = "Keep focus on direct middle-label boundaries unless this pair grows in future audits."

    if action == "dataset_label_review" and pair in {
        (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.INCORRECT.value),
        (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.INCORRECT.value),
    } and coverage == 0.0 and not present:
        action = "refine_concept_metadata"
        evidence = (
            f"Expected {expected} row had no detected concept overlap; key concept wording may be too narrow."
        )
        suggested = "Review key_concepts and concept aliases before tuning middle-label rules."

    if action == "leave_as_known_limitation" and expected_missing != detected_missing and expected in MIDDLE_LABELS:
        action = "refine_concept_metadata"
        evidence = "Dataset missing_concepts and evaluator-detected missing concepts disagree."
        suggested = "Align dataset concept metadata with evaluator-detectable concept wording."
    elif action == "leave_as_known_limitation" and semantic_label in {
        EvaluationLabel.PARTIALLY_CORRECT.value,
        EvaluationLabel.INCORRECT.value,
    } and semantic_similarity is not None and 0.45 <= semantic_similarity <= 0.75:
        action = "likely_classifier_needed"
        evidence = "Semantic baseline is in a middle range where fixed thresholds do not separate labels."
        suggested = "Consider a classifier design only after metadata and narrow rule review."

    return {
        "primary_action": action,
        "evidence": evidence,
        "suggested_next_step": suggested,
    }


def build_next_action_rows(predictions: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return action rows for incorrect middle-label predictions."""
    rows = []
    for row in predictions:
        if row["correct_or_wrong"] != "wrong":
            continue
        rows.append({**row, **assign_primary_action(row)})
    return rows


def _pair_rows(rows: list[dict[str, str]], pairs: set[tuple[str, str]]) -> list[dict[str, str]]:
    return [
        row
        for row in rows
        if row["correct_or_wrong"] == "wrong"
        and (row["expected_label"], row["predicted_label"]) in pairs
    ]


def build_output_groups(
    predictions: list[dict[str, str]],
    action_rows: list[dict[str, str]],
) -> dict[str, list[dict[str, str]]]:
    errors = [row for row in predictions if row["correct_or_wrong"] == "wrong"]
    dataset_review_candidates = [
        row
        for row in action_rows
        if row["primary_action"] in {"dataset_label_review", "refine_concept_metadata"}
    ]
    return {
        "middle_label_predictions.csv": predictions,
        "middle_label_errors.csv": errors,
        "partial_vs_missing_confusions.csv": _pair_rows(
            predictions,
            {
                (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
                (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
            },
        ),
        "missing_vs_incorrect_confusions.csv": _pair_rows(
            predictions,
            {
                (EvaluationLabel.MISSING_KEY_CONCEPT.value, EvaluationLabel.INCORRECT.value),
                (EvaluationLabel.INCORRECT.value, EvaluationLabel.MISSING_KEY_CONCEPT.value),
            },
        ),
        "partial_vs_incorrect_confusions.csv": _pair_rows(
            predictions,
            {
                (EvaluationLabel.PARTIALLY_CORRECT.value, EvaluationLabel.INCORRECT.value),
                (EvaluationLabel.INCORRECT.value, EvaluationLabel.PARTIALLY_CORRECT.value),
            },
        ),
        "middle_label_dataset_review_candidates.csv": dataset_review_candidates,
        "middle_label_next_action_summary.csv": action_rows,
    }


def write_outputs(
    predictions: list[dict[str, str]],
    action_rows: list[dict[str, str]],
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Write middle-label audit outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for filename, rows in build_output_groups(predictions, action_rows).items():
        path = output_dir / filename
        fieldnames = ACTION_FIELDNAMES if rows and "primary_action" in rows[0] else PREDICTION_FIELDNAMES
        if filename in {
            "middle_label_dataset_review_candidates.csv",
            "middle_label_next_action_summary.csv",
        }:
            fieldnames = ACTION_FIELDNAMES
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        outputs[filename] = path
    return outputs


def summarize(predictions: list[dict[str, str]], action_rows: list[dict[str, str]]) -> dict:
    errors = [row for row in predictions if row["correct_or_wrong"] == "wrong"]
    return {
        "total_middle_label_rows": len(predictions),
        "middle_label_errors": len(errors),
        "confusion_counts": Counter((row["expected_label"], row["predicted_label"]) for row in errors),
        "errors_by_topic": Counter(row["topic"] for row in errors),
        "errors_by_final_decision_rule": Counter(row["final_decision_rule"] for row in errors),
        "errors_by_primary_action": Counter(row["primary_action"] for row in action_rows),
        "dataset_review_candidate_count": sum(
            1
            for row in action_rows
            if row["primary_action"] in {"dataset_label_review", "refine_concept_metadata"}
        ),
        "classifier_needed_candidate_count": sum(
            1 for row in action_rows if row["primary_action"] == "likely_classifier_needed"
        ),
    }


def _format_counter(title: str, counter: Counter, limit: int = 20) -> list[str]:
    lines = [title]
    if not counter:
        return [title, "none"]
    for key, count in counter.most_common(limit):
        label = " -> ".join(key) if isinstance(key, tuple) else str(key)
        lines.append(f"{label}: {count}")
    return lines


def format_summary(predictions: list[dict[str, str]], action_rows: list[dict[str, str]]) -> str:
    summary = summarize(predictions, action_rows)
    lines = [
        "Middle-Label Separation Audit",
        f"Total middle-label rows: {summary['total_middle_label_rows']}",
        f"Middle-label errors: {summary['middle_label_errors']}",
        "",
        *_format_counter("Confusion counts:", summary["confusion_counts"]),
        "",
        *_format_counter("Errors by topic:", summary["errors_by_topic"]),
        "",
        *_format_counter("Errors by final decision rule:", summary["errors_by_final_decision_rule"]),
        "",
        *_format_counter("Errors by primary action:", summary["errors_by_primary_action"]),
        "",
        f"Dataset-review candidate count: {summary['dataset_review_candidate_count']}",
        f"Classifier-needed candidate count: {summary['classifier_needed_candidate_count']}",
    ]
    return "\n".join(lines)


def main() -> int:
    rows = load_dataset(DEFAULT_DATASET_PATH)
    semantic_evaluator = _semantic_evaluator_for_run()
    predictions = build_middle_label_prediction_rows(rows, semantic_evaluator)
    action_rows = build_next_action_rows(predictions)
    outputs = write_outputs(predictions, action_rows)
    print(format_summary(predictions, action_rows))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
