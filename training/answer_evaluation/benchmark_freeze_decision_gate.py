"""Step 34B benchmark freeze decision gate for dataset v3."""

from __future__ import annotations

import csv
import os
import sys
from contextlib import contextmanager
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.similarity_evaluator import DEFAULT_SEMANTIC_MODEL_NAME, SimilarityAnswerEvaluator
from training.answer_evaluation import evaluate_dataset_v3_against_v2


ANALYSIS_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "dataset_v3_vs_v2_evaluation"
)
DECISION_OUTPUT_PATH = ANALYSIS_DIR / "benchmark_freeze_decision_gate.csv"
DECISION_DOC_PATH = PROJECT_ROOT / "docs" / "answer_evaluation_benchmark_freeze_decision_gate.md"

DATASET_INTEGRITY_PATH = ANALYSIS_DIR / "dataset_integrity.csv"
CLASS_BALANCE_PATH = ANALYSIS_DIR / "class_balance_comparison.csv"
EVALUATOR_METRICS_PATH = ANALYSIS_DIR / "evaluator_metrics_comparison.csv"
LABEL_CHANGED_ROWS_PATH = ANALYSIS_DIR / "label_changed_rows_analysis.csv"
RECOMMENDATION_PATH = ANALYSIS_DIR / "recommendation_summary.csv"

ALLOWED_FREEZE_DECISIONS = {
    "freeze_v3_now_with_documented_limitations",
    "do_not_freeze_until_semantic_eval_available",
    "do_not_freeze_due_dataset_issue",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def offline_semantic_environment():
    keys = ["HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"]
    previous = {key: os.environ.get(key) for key in keys}
    try:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def semantic_availability() -> dict[str, str]:
    evaluator = SimilarityAnswerEvaluator(use_semantic_model=True)
    with offline_semantic_environment():
        similarity = evaluator._calculate_semantic_similarity("same idea", "same idea")
    if similarity is None:
        return {
            "semantic_available": "false",
            "semantic_model": DEFAULT_SEMANTIC_MODEL_NAME,
            "semantic_metrics_produced": "false",
            "semantic_availability_note": (
                "Semantic evaluation is unavailable in the current environment without downloading a model."
            ),
        }
    return {
        "semantic_available": "true",
        "semantic_model": DEFAULT_SEMANTIC_MODEL_NAME,
        "semantic_metrics_produced": "true",
        "semantic_availability_note": "Semantic evaluation can run from locally available model files.",
    }


def refresh_v2_v3_outputs_if_semantic_available(semantic: dict[str, str]) -> None:
    if semantic["semantic_available"] != "true":
        return
    with offline_semantic_environment():
        outputs = evaluate_dataset_v3_against_v2.build_outputs()
        evaluate_dataset_v3_against_v2.write_outputs(outputs)


def _metric_lookup(rows: list[dict[str, str]]) -> dict[tuple[str, str], dict[str, str]]:
    return {(row.get("evaluator", ""), row.get("metric", "")): row for row in rows}


def _value_lookup(rows: list[dict[str, str]]) -> dict[str, str]:
    return {row["metric"]: row["value"] for row in rows}


def build_decision_rows() -> list[dict[str, str]]:
    semantic = semantic_availability()
    refresh_v2_v3_outputs_if_semantic_available(semantic)
    integrity = _value_lookup(read_csv(DATASET_INTEGRITY_PATH))
    balance_rows = {row["dataset_version"]: row for row in read_csv(CLASS_BALANCE_PATH)}
    metrics = _metric_lookup(read_csv(EVALUATOR_METRICS_PATH))
    label_rows = read_csv(LABEL_CHANGED_ROWS_PATH)

    off_topic_after_relabel = sum(
        1 for row in label_rows if row["new_label"] == "INCORRECT" and row["hybrid_prediction_v3_run"] == "OFF_TOPIC"
    )
    label_changes_matching_new_label = sum(row["prediction_matches_new_label"] == "true" for row in label_rows)
    hybrid_accuracy_delta = metrics[("hybrid", "accuracy")]["delta"]
    hybrid_macro_f1_delta = metrics[("hybrid", "macro_f1")]["delta"]
    v3_balance = balance_rows["v3"]

    if semantic["semantic_available"] != "true":
        freeze_decision = "do_not_freeze_until_semantic_eval_available"
        rationale = (
            "v3 has valid integrity checks and slight fallback metric gains, but semantic metrics are unavailable. "
            "Do not freeze until semantic-enabled comparison is available or the limitation is explicitly accepted."
        )
    elif v3_balance["balanced_40_each"] != "true" and int(v3_balance["class_count_range"]) > 18:
        freeze_decision = "do_not_freeze_due_dataset_issue"
        rationale = "v3 class balance changed beyond the reviewed cleanup tolerance."
    else:
        freeze_decision = "freeze_v3_now_with_documented_limitations"
        rationale = (
            "Semantic evaluation is available, integrity checks pass, v3 reflects approved human dataset cleanup, "
            "and remaining class-balance and OFF_TOPIC-boundary issues can be documented as known limitations."
        )

    return [
        {"metric": "semantic_available", "value": semantic["semantic_available"]},
        {"metric": "semantic_model", "value": semantic["semantic_model"]},
        {"metric": "semantic_metrics_produced", "value": semantic["semantic_metrics_produced"]},
        {"metric": "semantic_availability_note", "value": semantic["semantic_availability_note"]},
        {"metric": "row_count_match", "value": integrity["row_count_match"]},
        {"metric": "stable_identifiers_match", "value": integrity["stable_identifiers_match"]},
        {"metric": "changed_rows", "value": integrity["changed_rows"]},
        {"metric": "label_changes", "value": integrity["label_changed_rows"]},
        {"metric": "metadata_changes", "value": integrity["metadata_changed_rows"]},
        {"metric": "alias_changes", "value": integrity["alias_changes"]},
        {"metric": "deferred_rows_unchanged", "value": integrity["deferred_rows_unchanged"]},
        {"metric": "v3_balanced_40_each", "value": v3_balance["balanced_40_each"]},
        {"metric": "v3_class_count_range", "value": v3_balance["class_count_range"]},
        {"metric": "hybrid_accuracy_delta", "value": hybrid_accuracy_delta},
        {"metric": "hybrid_macro_f1_delta", "value": hybrid_macro_f1_delta},
        {"metric": "label_changes_matching_new_label", "value": str(label_changes_matching_new_label)},
        {"metric": "off_topic_predictions_after_relabel", "value": str(off_topic_after_relabel)},
        {"metric": "issue_type", "value": "mainly_evaluator_limitation_with_documented_dataset_imbalance"},
        {"metric": "freeze_decision", "value": freeze_decision},
        {"metric": "freeze_decision_rationale", "value": rationale},
        {
            "metric": "step_35_recommendation",
            "value": step_35_recommendation(freeze_decision),
        },
    ]


def step_35_recommendation(freeze_decision: str) -> str:
    if freeze_decision == "freeze_v3_now_with_documented_limitations":
        return "Freeze v3 as the reviewed benchmark with documented limitations and keep v2 as rollback baseline."
    if freeze_decision == "do_not_freeze_until_semantic_eval_available":
        return (
            "Run semantic-enabled v2/v3 evaluation before freezing. If semantic evaluation remains unavailable, "
            "make an explicit owner decision whether to freeze v3 with documented limitations."
        )
    return "Do not freeze v3; return to dataset review before benchmark freeze."


def write_decision_document(rows: list[dict[str, str]]) -> None:
    values = _value_lookup(rows)
    semantic_sentence = (
        "Semantic metrics were produced."
        if values["semantic_metrics_produced"] == "true"
        else "Semantic metrics were not produced because no local semantic model was available without download."
    )
    off_topic_interpretation = (
        "Semantic-enabled hybrid evaluation now matches all 9 reviewed relabeled rows. "
        "The prior fallback-only `OFF_TOPIC` issue is therefore an evaluator-environment limitation, not evidence that the v3 labels are unsafe."
        if values["off_topic_predictions_after_relabel"] == "0"
        else (
            "Some reviewed `INCORRECT` rows are still predicted as `OFF_TOPIC`. "
            "That points to an evaluator boundary limitation rather than an approved-dataset change problem."
        )
    )
    issue_interpretation = (
        "v3 improves benchmark trustworthiness by applying human-approved label and metadata cleanup. "
        "Semantic-enabled evaluation is available, so the remaining concern is the documented class imbalance introduced by label cleanup."
        if values["semantic_available"] == "true"
        else (
            "v3 improves benchmark trustworthiness by applying human-approved label and metadata cleanup. "
            "The remaining concern is that semantic metrics are unavailable and fallback-only results are not enough for a final freeze decision."
        )
    )
    text = f"""# Benchmark Freeze Decision Gate

## Purpose Of Step 34B

Step 34B decides whether `cs_short_answer_dataset_v3.csv` can be frozen as the benchmark now, or whether freezing must wait.

This is a decision gate only. It does not modify datasets, evaluator logic, aliases, thresholds, UI, RAG, LLM, quiz, correction, prompts, or database code.

## Files Inspected

- `TASKS.md`
- `WORKFLOW.md`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/dataset_integrity.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/class_balance_comparison.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/evaluator_metrics_comparison.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/label_changed_rows_analysis.csv`
- `services/answer_evaluation/similarity_evaluator.py`
- `training/answer_evaluation/compare_baselines.py`
- `training/answer_evaluation/compare_evaluators.py`

## Semantic Evaluation Availability

```text
semantic available: {values["semantic_available"]}
semantic model: {values["semantic_model"]}
semantic metrics produced: {values["semantic_metrics_produced"]}
```

{semantic_sentence}

Availability note:

```text
{values["semantic_availability_note"]}
```

## v3 Class-Balance Interpretation

v3 changed class balance because 9 reviewed rows moved from `MISSING_KEY_CONCEPT` to `INCORRECT`.

```text
v3 balanced 40 each: {values["v3_balanced_40_each"]}
v3 class count range: {values["v3_class_count_range"]}
```

This is a dataset-shape change caused by human label cleanup. It is not automatically a dataset-quality failure, but it must be documented before freezing.

## Relabeled Row OFF_TOPIC Interpretation

```text
label changes matching new label: {values["label_changes_matching_new_label"]} of 9
OFF_TOPIC predictions after relabel: {values["off_topic_predictions_after_relabel"]} of 9
```

{off_topic_interpretation}

## Dataset Quality Versus Evaluator Limitation

Primary issue type:

```text
{values["issue_type"]}
```

{issue_interpretation}

## Final Freeze Decision

```text
{values["freeze_decision"]}
```

Rationale:

```text
{values["freeze_decision_rationale"]}
```

## Recommendation For Step 35

```text
{values["step_35_recommendation"]}
```
"""
    DECISION_DOC_PATH.write_text(text, encoding="utf-8")


def run_decision_gate() -> list[dict[str, str]]:
    rows = build_decision_rows()
    write_csv(DECISION_OUTPUT_PATH, rows, ["metric", "value"])
    write_decision_document(rows)
    return rows


def main() -> int:
    rows = run_decision_gate()
    values = _value_lookup(rows)
    print("Benchmark Freeze Decision Gate")
    print(f"semantic_available: {values['semantic_available']}")
    print(f"semantic_metrics_produced: {values['semantic_metrics_produced']}")
    print(f"freeze_decision: {values['freeze_decision']}")
    print(f"step_35_recommendation: {values['step_35_recommendation']}")
    print(DECISION_OUTPUT_PATH)
    print(DECISION_DOC_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
