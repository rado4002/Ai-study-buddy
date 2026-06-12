"""Analyze row-level deltas for Step 23 OFF_TOPIC candidates."""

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
from training.answer_evaluation.evaluate_baseline import load_dataset


ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis"
DELTA_ANALYSIS_PATH = ANALYSIS_DIR / "offtopic_candidate_delta_analysis.csv"
RESCUED_RELATED_PATH = ANALYSIS_DIR / "offtopic_rescued_related_answers.csv"
CORRECT_REGRESSIONS_PATH = ANALYSIS_DIR / "offtopic_correct_regressions.csv"
TRADEOFF_SUMMARY_PATH = ANALYSIS_DIR / "offtopic_candidate_tradeoff_summary.csv"

BEST_STEP23_CANDIDATES = [
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
]

FIELDNAMES = [
    "candidate",
    "id",
    "topic",
    "expected_label",
    "current_default_prediction",
    "candidate_prediction",
    "improvement_or_regression",
    "semantic_similarity",
    "semantic_baseline_label",
    "concept_coverage_ratio",
    "present_concepts",
    "missing_concepts",
    "misconception_detected",
    "current_decision_rule",
    "candidate_decision_rule",
    "likely_reason",
]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze OFF_TOPIC candidate row deltas.")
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


def _join(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def _likely_reason(
    expected: str,
    current_prediction: str,
    candidate_prediction: str,
    current_rule: str,
    candidate_rule: str,
) -> str:
    if current_prediction == EvaluationLabel.OFF_TOPIC.value and candidate_prediction != EvaluationLabel.OFF_TOPIC.value:
        if candidate_prediction == expected:
            return "Candidate rescued a related answer that current default marked OFF_TOPIC."
        return "Candidate moved a false OFF_TOPIC to a weaker non-OFF_TOPIC label."
    if expected == EvaluationLabel.CORRECT.value and current_prediction == expected and candidate_prediction != expected:
        return "Candidate relaxed OFF_TOPIC before preserving the current correct-answer path."
    if current_prediction == expected and candidate_prediction != expected:
        return "Candidate changed a previously correct default prediction."
    if current_prediction != expected and candidate_prediction == expected:
        return "Candidate fixed a current default error."
    return f"Decision changed from {current_rule} to {candidate_rule}."


def _delta_category(expected: str, current_prediction: str, candidate_prediction: str) -> str:
    if current_prediction == candidate_prediction:
        return "unchanged"
    current_correct = current_prediction == expected
    candidate_correct = candidate_prediction == expected
    if not current_correct and candidate_correct:
        return "improvement"
    if current_correct and not candidate_correct:
        return "regression"
    if current_prediction == EvaluationLabel.OFF_TOPIC.value and expected != EvaluationLabel.OFF_TOPIC.value:
        return "offtopic_rescue_tradeoff"
    if expected == EvaluationLabel.CORRECT.value and candidate_prediction != expected:
        return "correct_regression"
    return "changed_error"


def _trace_for(
    row: dict[str, str],
    policy: str,
    semantic_evaluator: SimilarityAnswerEvaluator | None,
):
    evaluator = HybridAnswerEvaluator(
        key_concepts=row.get("key_concepts"),
        semantic_similarity_evaluator=semantic_evaluator,
        policy=policy,
    )
    return evaluator.evaluate_with_trace(build_input(row))


def build_delta_rows(
    rows: list[dict[str, str]],
    semantic_evaluator: SimilarityAnswerEvaluator | None = None,
    candidates: list[str] | None = None,
) -> list[dict[str, str]]:
    """Return changed rows between current default and OFF_TOPIC candidates."""
    candidate_policies = candidates or BEST_STEP23_CANDIDATES
    deltas: list[dict[str, str]] = []

    for row in rows:
        current_trace = _trace_for(row, MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY, semantic_evaluator)
        current_prediction = current_trace.result.label.value
        expected = row["label"]
        for candidate in candidate_policies:
            candidate_trace = _trace_for(row, candidate, semantic_evaluator)
            candidate_prediction = candidate_trace.result.label.value
            if candidate_prediction == current_prediction:
                continue
            category = _delta_category(expected, current_prediction, candidate_prediction)
            deltas.append(
                {
                    "candidate": candidate,
                    "id": row["id"],
                    "topic": row.get("topic", ""),
                    "expected_label": expected,
                    "current_default_prediction": current_prediction,
                    "candidate_prediction": candidate_prediction,
                    "improvement_or_regression": category,
                    "semantic_similarity": (
                        f"{candidate_trace.semantic_similarity:.4f}"
                        if candidate_trace.semantic_similarity is not None
                        else ""
                    ),
                    "semantic_baseline_label": (
                        candidate_trace.semantic_baseline_label.value
                        if candidate_trace.semantic_baseline_label
                        else ""
                    ),
                    "concept_coverage_ratio": f"{candidate_trace.concept_coverage_ratio:.4f}",
                    "present_concepts": _join(candidate_trace.present_concepts),
                    "missing_concepts": _join(candidate_trace.missing_concepts),
                    "misconception_detected": str(candidate_trace.misconception_detected).lower(),
                    "current_decision_rule": current_trace.final_decision_rule_fired,
                    "candidate_decision_rule": candidate_trace.final_decision_rule_fired,
                    "likely_reason": _likely_reason(
                        expected,
                        current_prediction,
                        candidate_prediction,
                        current_trace.final_decision_rule_fired,
                        candidate_trace.final_decision_rule_fired,
                    ),
                }
            )
    return deltas


def _rescue_rows(delta_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        row
        for row in delta_rows
        if row["current_default_prediction"] == EvaluationLabel.OFF_TOPIC.value
        and row["expected_label"] != EvaluationLabel.OFF_TOPIC.value
        and row["candidate_prediction"] != EvaluationLabel.OFF_TOPIC.value
    ]


def _correct_regression_rows(delta_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        row
        for row in delta_rows
        if row["expected_label"] == EvaluationLabel.CORRECT.value
        and row["current_default_prediction"] == EvaluationLabel.CORRECT.value
        and row["candidate_prediction"] != EvaluationLabel.CORRECT.value
    ]


def build_tradeoff_summary(delta_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return per-candidate counts for changed rows."""
    candidates = sorted({row["candidate"] for row in delta_rows})
    summary_rows = []
    for candidate in candidates:
        candidate_rows = [row for row in delta_rows if row["candidate"] == candidate]
        categories = Counter(row["improvement_or_regression"] for row in candidate_rows)
        rescued = _rescue_rows(candidate_rows)
        correct_regressions = _correct_regression_rows(candidate_rows)
        summary_rows.append(
            {
                "candidate": candidate,
                "changed_rows": str(len(candidate_rows)),
                "improvements": str(categories["improvement"]),
                "regressions": str(categories["regression"] + categories["correct_regression"]),
                "changed_errors": str(categories["changed_error"]),
                "offtopic_rescue_tradeoffs": str(categories["offtopic_rescue_tradeoff"]),
                "rescued_related_answers": str(len(rescued)),
                "correct_regressions": str(len(correct_regressions)),
                "correct_to_missing_key_concept": str(
                    sum(
                        1
                        for row in candidate_rows
                        if row["expected_label"] == EvaluationLabel.CORRECT.value
                        and row["current_default_prediction"] == EvaluationLabel.CORRECT.value
                        and row["candidate_prediction"] == EvaluationLabel.MISSING_KEY_CONCEPT.value
                    )
                ),
                "correct_to_partially_correct": str(
                    sum(
                        1
                        for row in candidate_rows
                        if row["expected_label"] == EvaluationLabel.CORRECT.value
                        and row["current_default_prediction"] == EvaluationLabel.CORRECT.value
                        and row["candidate_prediction"] == EvaluationLabel.PARTIALLY_CORRECT.value
                    )
                ),
            }
        )
    return summary_rows


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_delta_outputs(
    delta_rows: list[dict[str, str]],
    output_dir: Path = ANALYSIS_DIR,
) -> dict[str, Path]:
    """Write all delta analysis CSV outputs."""
    outputs = {
        "delta_analysis": output_dir / "offtopic_candidate_delta_analysis.csv",
        "rescued_related_answers": output_dir / "offtopic_rescued_related_answers.csv",
        "correct_regressions": output_dir / "offtopic_correct_regressions.csv",
        "tradeoff_summary": output_dir / "offtopic_candidate_tradeoff_summary.csv",
    }
    _write_csv(outputs["delta_analysis"], delta_rows, FIELDNAMES)
    _write_csv(outputs["rescued_related_answers"], _rescue_rows(delta_rows), FIELDNAMES)
    _write_csv(outputs["correct_regressions"], _correct_regression_rows(delta_rows), FIELDNAMES)
    summary_rows = build_tradeoff_summary(delta_rows)
    summary_fields = list(summary_rows[0]) if summary_rows else ["candidate"]
    _write_csv(outputs["tradeoff_summary"], summary_rows, summary_fields)
    return outputs


def format_report(delta_rows: list[dict[str, str]]) -> str:
    summary = build_tradeoff_summary(delta_rows)
    lines = [
        "OFF_TOPIC Candidate Delta Analysis",
        "candidate,changed_rows,improvements,regressions,changed_errors,offtopic_rescue_tradeoffs,rescued_related_answers,correct_regressions",
    ]
    for row in summary:
        lines.append(
            f"{row['candidate']},{row['changed_rows']},{row['improvements']},"
            f"{row['regressions']},{row['changed_errors']},{row['offtopic_rescue_tradeoffs']},"
            f"{row['rescued_related_answers']},{row['correct_regressions']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_dataset(args.dataset)
    except ValueError as exc:
        print(str(exc))
        return 1

    delta_rows = build_delta_rows(rows, _semantic_evaluator_for_run())
    outputs = write_delta_outputs(delta_rows)
    print(format_report(delta_rows))
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
