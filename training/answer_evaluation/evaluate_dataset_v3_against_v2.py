"""Evaluate dataset v3 against v2 without changing datasets or evaluator logic."""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from training.answer_evaluation.compare_evaluators import compare_evaluators
from training.answer_evaluation.evaluate_baseline import BASELINE_LABELS, load_dataset


DATASET_V2_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv"
DATASET_V3_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v3.csv"
PLAN_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "human_review_zero_coverage_mkc_implementation_plan"
)
LABEL_PATCH_PATH = PLAN_DIR / "approved_label_patch_preview.csv"
METADATA_PATCH_PATH = PLAN_DIR / "approved_metadata_patch_preview.csv"
ALIAS_PATCH_PATH = PLAN_DIR / "approved_alias_patch_preview.csv"
DEFERRED_PATH = PLAN_DIR / "deferred_decisions.csv"
OUTPUT_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "dataset_v3_vs_v2_evaluation"
)

DATASET_FIELDS_EXCLUDED_FROM_ALIAS_CHECK = {"key_concepts", "missing_concepts", "label"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rows_by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in rows}


def safe_ids(rows: list[dict[str, str]]) -> set[str]:
    return {row["id"] for row in rows if row.get("safe_to_apply", "") == "yes"}


def changed_fields(v2_row: dict[str, str], v3_row: dict[str, str]) -> list[str]:
    return [field for field in v2_row if v2_row.get(field, "") != v3_row.get(field, "")]


def macro_f1(metrics: dict) -> float:
    per_label = metrics["per_label_metrics"]
    return sum(per_label[label]["f1"] for label in BASELINE_LABELS) / len(BASELINE_LABELS)


def metric_rows(v2_comparison: dict, v3_comparison: dict) -> list[dict[str, str]]:
    rows = []
    for evaluator_name in ("lexical", "semantic", "hybrid"):
        v2_metrics = v2_comparison.get(evaluator_name)
        v3_metrics = v3_comparison.get(evaluator_name)
        if not v2_metrics or not v3_metrics:
            rows.append(
                {
                    "evaluator": evaluator_name,
                    "metric": "status",
                    "v2_value": "unavailable",
                    "v3_value": "unavailable",
                    "delta": "",
                }
            )
            continue
        for metric_name, v2_value, v3_value in (
            ("accuracy", v2_metrics["accuracy"], v3_metrics["accuracy"]),
            ("macro_f1", macro_f1(v2_metrics), macro_f1(v3_metrics)),
        ):
            rows.append(
                {
                    "evaluator": evaluator_name,
                    "metric": metric_name,
                    "v2_value": f"{v2_value:.6f}",
                    "v3_value": f"{v3_value:.6f}",
                    "delta": f"{v3_value - v2_value:.6f}",
                }
            )
    return rows


def per_label_metric_rows(v2_comparison: dict, v3_comparison: dict) -> list[dict[str, str]]:
    rows = []
    for evaluator_name in ("lexical", "semantic", "hybrid"):
        v2_metrics = v2_comparison.get(evaluator_name)
        v3_metrics = v3_comparison.get(evaluator_name)
        if not v2_metrics or not v3_metrics:
            continue
        for label in BASELINE_LABELS:
            for metric_name in ("precision", "recall", "f1"):
                v2_value = v2_metrics["per_label_metrics"][label][metric_name]
                v3_value = v3_metrics["per_label_metrics"][label][metric_name]
                rows.append(
                    {
                        "evaluator": evaluator_name,
                        "label": label,
                        "metric": metric_name,
                        "v2_value": f"{v2_value:.6f}",
                        "v3_value": f"{v3_value:.6f}",
                        "delta": f"{v3_value - v2_value:.6f}",
                    }
                )
    return rows


def confusion_rows(comparison: dict, dataset_version: str) -> list[dict[str, str]]:
    rows = []
    for evaluator_name in ("lexical", "semantic", "hybrid"):
        metrics = comparison.get(evaluator_name)
        if not metrics:
            continue
        matrix = metrics["confusion_matrix"]
        for expected in BASELINE_LABELS:
            for predicted in BASELINE_LABELS:
                rows.append(
                    {
                        "dataset_version": dataset_version,
                        "evaluator": evaluator_name,
                        "expected_label": expected,
                        "predicted_label": predicted,
                        "count": str(matrix[expected].get(predicted, 0)),
                    }
                )
    return rows


def label_distribution_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    v2_counts = Counter(row["label"] for row in v2_rows)
    v3_counts = Counter(row["label"] for row in v3_rows)
    return [
        {
            "label": label,
            "v2_count": str(v2_counts[label]),
            "v3_count": str(v3_counts[label]),
            "delta": str(v3_counts[label] - v2_counts[label]),
        }
        for label in BASELINE_LABELS
    ]


def class_balance_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for version, dataset_rows in (("v2", v2_rows), ("v3", v3_rows)):
        counts = Counter(row["label"] for row in dataset_rows)
        values = [counts[label] for label in BASELINE_LABELS]
        rows.append(
            {
                "dataset_version": version,
                "total_rows": str(len(dataset_rows)),
                "min_class_count": str(min(values)),
                "max_class_count": str(max(values)),
                "class_count_range": str(max(values) - min(values)),
                "balanced_40_each": str(all(value == 40 for value in values)).lower(),
            }
        )
    return rows


def row_change_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    v3_lookup = rows_by_id(v3_rows)
    rows = []
    for v2_row in v2_rows:
        v3_row = v3_lookup[v2_row["id"]]
        fields = changed_fields(v2_row, v3_row)
        if fields:
            rows.append(
                {
                    "id": v2_row["id"],
                    "topic": v2_row["topic"],
                    "changed_fields": "; ".join(fields),
                    "field_change_count": str(len(fields)),
                }
            )
    return rows


def label_changed_rows(
    v2_rows: list[dict[str, str]],
    v3_rows: list[dict[str, str]],
    v2_comparison: dict,
    v3_comparison: dict,
) -> list[dict[str, str]]:
    v2_lookup = rows_by_id(v2_rows)
    v3_lookup = rows_by_id(v3_rows)
    id_order = [row["id"] for row in v2_rows]
    rows = []
    v2_hybrid_predictions = v2_comparison["hybrid"]["y_pred"]
    v3_hybrid_predictions = v3_comparison["hybrid"]["y_pred"]
    for index, row_id in enumerate(id_order):
        v2_row = v2_lookup[row_id]
        v3_row = v3_lookup[row_id]
        if v2_row["label"] == v3_row["label"]:
            continue
        v2_prediction = v2_hybrid_predictions[index]
        v3_prediction = v3_hybrid_predictions[index]
        rows.append(
            {
                "id": row_id,
                "topic": v2_row["topic"],
                "previous_label": v2_row["label"],
                "new_label": v3_row["label"],
                "hybrid_prediction_v2_run": v2_prediction,
                "hybrid_prediction_v3_run": v3_prediction,
                "prediction_matches_previous_label": str(v2_prediction == v2_row["label"]).lower(),
                "prediction_matches_new_label": str(v3_prediction == v3_row["label"]).lower(),
                "benchmark_trustworthiness_note": (
                    "Human review found the previous MISSING_KEY_CONCEPT label too generous; "
                    "the new INCORRECT label better matches weak concept evidence."
                ),
            }
        )
    return rows


def metadata_changed_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    v3_lookup = rows_by_id(v3_rows)
    rows = []
    for v2_row in v2_rows:
        v3_row = v3_lookup[v2_row["id"]]
        changed = []
        if v2_row["key_concepts"] != v3_row["key_concepts"]:
            changed.append("key_concepts")
        if v2_row["missing_concepts"] != v3_row["missing_concepts"]:
            changed.append("missing_concepts")
        if not changed:
            continue
        rows.append(
            {
                "id": v2_row["id"],
                "topic": v2_row["topic"],
                "changed_fields": "; ".join(changed),
                "v2_key_concepts": v2_row["key_concepts"],
                "v3_key_concepts": v3_row["key_concepts"],
                "v2_missing_concepts": v2_row["missing_concepts"],
                "v3_missing_concepts": v3_row["missing_concepts"],
                "benchmark_clarity_note": "Approved metadata aligns missing concepts with evaluator-visible key concept wording.",
            }
        )
    return rows


def deferred_integrity_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    deferred_ids = {row["id"] for row in read_csv(DEFERRED_PATH)}
    v2_lookup = rows_by_id(v2_rows)
    v3_lookup = rows_by_id(v3_rows)
    return [
        {
            "id": row_id,
            "unchanged": str(v2_lookup[row_id] == v3_lookup[row_id]).lower(),
        }
        for row_id in sorted(deferred_ids)
    ]


def dataset_integrity_rows(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    v2_ids = [row["id"] for row in v2_rows]
    v3_ids = [row["id"] for row in v3_rows]
    changed = row_change_rows(v2_rows, v3_rows)
    label_changes = [row for row in changed if "label" in row["changed_fields"].split("; ")]
    metadata_changes = [
        row
        for row in changed
        if "key_concepts" in row["changed_fields"].split("; ")
        or "missing_concepts" in row["changed_fields"].split("; ")
    ]
    alias_change_count = sum(
        1
        for row in changed
        if any(field not in DATASET_FIELDS_EXCLUDED_FROM_ALIAS_CHECK for field in row["changed_fields"].split("; "))
    )
    return [
        {"metric": "v2_row_count", "value": str(len(v2_rows))},
        {"metric": "v3_row_count", "value": str(len(v3_rows))},
        {"metric": "row_count_match", "value": str(len(v2_rows) == len(v3_rows)).lower()},
        {"metric": "stable_identifiers_match", "value": str(v2_ids == v3_ids).lower()},
        {"metric": "changed_rows", "value": str(len(changed))},
        {"metric": "label_changed_rows", "value": str(len(label_changes))},
        {"metric": "metadata_changed_rows", "value": str(len(metadata_changes))},
        {"metric": "alias_changes", "value": str(alias_change_count)},
        {"metric": "deferred_rows_unchanged", "value": str(all(row["unchanged"] == "true" for row in deferred_integrity_rows(v2_rows, v3_rows))).lower()},
    ]


def recommendation_rows(metrics: list[dict[str, str]], label_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    metric_lookup = {(row["evaluator"], row["metric"]): row for row in metrics}
    hybrid_accuracy_delta = float(metric_lookup[("hybrid", "accuracy")]["delta"])
    all_label_changes_improve_match = all(row["prediction_matches_new_label"] == "true" for row in label_rows)
    if hybrid_accuracy_delta > 0 and all_label_changes_improve_match:
        recommendation = "freeze_v3_but_keep_known_limitations_documented"
        rationale = (
            "v3 preserves row identity, applies only approved dataset cleanup, improves hybrid accuracy by label cleanup, "
            "and leaves evaluator logic unchanged."
        )
    else:
        recommendation = "do_not_freeze_yet"
        rationale = "v3 needs additional review because metric or row-level evidence did not clearly improve."
    return [
        {"metric": "recommendation", "value": recommendation},
        {"metric": "rationale", "value": rationale},
        {"metric": "hybrid_accuracy_delta", "value": f"{hybrid_accuracy_delta:.6f}"},
        {"metric": "label_changes_improve_hybrid_match", "value": str(all_label_changes_improve_match).lower()},
    ]


def build_outputs() -> dict[str, list[dict[str, str]]]:
    v2_rows = load_dataset(DATASET_V2_PATH)
    v3_rows = load_dataset(DATASET_V3_PATH)
    v2_comparison = compare_evaluators(v2_rows)
    v3_comparison = compare_evaluators(v3_rows)

    metrics = metric_rows(v2_comparison, v3_comparison)
    label_rows = label_changed_rows(v2_rows, v3_rows, v2_comparison, v3_comparison)
    return {
        "dataset_integrity.csv": dataset_integrity_rows(v2_rows, v3_rows),
        "row_changes.csv": row_change_rows(v2_rows, v3_rows),
        "label_distribution_comparison.csv": label_distribution_rows(v2_rows, v3_rows),
        "class_balance_comparison.csv": class_balance_rows(v2_rows, v3_rows),
        "evaluator_metrics_comparison.csv": metrics,
        "per_label_metrics_comparison.csv": per_label_metric_rows(v2_comparison, v3_comparison),
        "confusion_matrix_comparison.csv": [
            *confusion_rows(v2_comparison, "v2"),
            *confusion_rows(v3_comparison, "v3"),
        ],
        "label_changed_rows_analysis.csv": label_rows,
        "metadata_changed_rows_analysis.csv": metadata_changed_rows(v2_rows, v3_rows),
        "deferred_rows_integrity.csv": deferred_integrity_rows(v2_rows, v3_rows),
        "recommendation_summary.csv": recommendation_rows(metrics, label_rows),
    }


def write_outputs(outputs: dict[str, list[dict[str, str]]], output_dir: Path = OUTPUT_DIR) -> dict[str, Path]:
    fieldnames = {
        "dataset_integrity.csv": ["metric", "value"],
        "row_changes.csv": ["id", "topic", "changed_fields", "field_change_count"],
        "label_distribution_comparison.csv": ["label", "v2_count", "v3_count", "delta"],
        "class_balance_comparison.csv": [
            "dataset_version",
            "total_rows",
            "min_class_count",
            "max_class_count",
            "class_count_range",
            "balanced_40_each",
        ],
        "evaluator_metrics_comparison.csv": ["evaluator", "metric", "v2_value", "v3_value", "delta"],
        "per_label_metrics_comparison.csv": ["evaluator", "label", "metric", "v2_value", "v3_value", "delta"],
        "confusion_matrix_comparison.csv": [
            "dataset_version",
            "evaluator",
            "expected_label",
            "predicted_label",
            "count",
        ],
        "label_changed_rows_analysis.csv": [
            "id",
            "topic",
            "previous_label",
            "new_label",
            "hybrid_prediction_v2_run",
            "hybrid_prediction_v3_run",
            "prediction_matches_previous_label",
            "prediction_matches_new_label",
            "benchmark_trustworthiness_note",
        ],
        "metadata_changed_rows_analysis.csv": [
            "id",
            "topic",
            "changed_fields",
            "v2_key_concepts",
            "v3_key_concepts",
            "v2_missing_concepts",
            "v3_missing_concepts",
            "benchmark_clarity_note",
        ],
        "deferred_rows_integrity.csv": ["id", "unchanged"],
        "recommendation_summary.csv": ["metric", "value"],
    }
    written = {}
    for filename, rows in outputs.items():
        path = output_dir / filename
        write_csv(path, rows, fieldnames[filename])
        written[filename] = path
    return written


def main() -> int:
    outputs = build_outputs()
    written = write_outputs(outputs)
    integrity = {row["metric"]: row["value"] for row in outputs["dataset_integrity.csv"]}
    recommendation = {row["metric"]: row["value"] for row in outputs["recommendation_summary.csv"]}
    print("Dataset v3 vs v2 Evaluation")
    print(f"v2 rows: {integrity['v2_row_count']}")
    print(f"v3 rows: {integrity['v3_row_count']}")
    print(f"changed rows: {integrity['changed_rows']}")
    print(f"label changes: {integrity['label_changed_rows']}")
    print(f"metadata changes: {integrity['metadata_changed_rows']}")
    print(f"alias changes: {integrity['alias_changes']}")
    print(f"recommendation: {recommendation['recommendation']}")
    print("")
    print("Evaluation outputs:")
    for path in written.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
