"""Freeze the reviewed answer-evaluation benchmark manifest for dataset v3."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


DATASET_V2_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv"
DATASET_V3_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v3.csv"
ANALYSIS_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "dataset_v3_vs_v2_evaluation"
FREEZE_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "benchmark_freeze"
MANIFEST_PATH = FREEZE_DIR / "answer_evaluation_benchmark_manifest.json"

DATASET_INTEGRITY_PATH = ANALYSIS_DIR / "dataset_integrity.csv"
DEFERRED_ROWS_PATH = ANALYSIS_DIR / "deferred_rows_integrity.csv"
DECISION_GATE_PATH = ANALYSIS_DIR / "benchmark_freeze_decision_gate.csv"
METRICS_PATH = ANALYSIS_DIR / "evaluator_metrics_comparison.csv"

FROZEN_DECISION = "freeze_v3_now_with_documented_limitations"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def rows_by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in rows}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metric_values(path: Path) -> dict[str, str]:
    return {row["metric"]: row["value"] for row in read_csv(path)}


def validate_freeze_inputs(v2_rows: list[dict[str, str]], v3_rows: list[dict[str, str]]) -> dict[str, str]:
    if not DATASET_V2_PATH.exists():
        raise FileNotFoundError(DATASET_V2_PATH)
    if not DATASET_V3_PATH.exists():
        raise FileNotFoundError(DATASET_V3_PATH)
    if len(v2_rows) != 240:
        raise ValueError(f"Expected v2 row count 240, found {len(v2_rows)}")
    if len(v3_rows) != 240:
        raise ValueError(f"Expected v3 row count 240, found {len(v3_rows)}")

    v2_ids = [row["id"] for row in v2_rows]
    v3_ids = [row["id"] for row in v3_rows]
    if v2_ids != v3_ids:
        raise ValueError("v2 and v3 stable row identifiers do not match")

    integrity = metric_values(DATASET_INTEGRITY_PATH)
    expected_integrity = {
        "v2_row_count": "240",
        "v3_row_count": "240",
        "row_count_match": "true",
        "stable_identifiers_match": "true",
        "label_changed_rows": "9",
        "metadata_changed_rows": "5",
        "alias_changes": "0",
        "deferred_rows_unchanged": "true",
    }
    for key, expected in expected_integrity.items():
        if integrity.get(key) != expected:
            raise ValueError(f"Expected {key}={expected}, found {integrity.get(key)}")

    deferred_rows = read_csv(DEFERRED_ROWS_PATH)
    if len(deferred_rows) != 14:
        raise ValueError(f"Expected 14 deferred rows, found {len(deferred_rows)}")
    if any(row["unchanged"] != "true" for row in deferred_rows):
        raise ValueError("One or more deferred rows changed")

    decision = metric_values(DECISION_GATE_PATH)
    if decision.get("freeze_decision") != FROZEN_DECISION:
        raise ValueError(f"Freeze decision is not {FROZEN_DECISION}")
    return decision


def label_distribution(rows: list[dict[str, str]]) -> dict[str, int]:
    return dict(sorted(Counter(row["label"] for row in rows).items()))


def metrics_summary() -> dict[str, dict[str, str]]:
    summary: dict[str, dict[str, str]] = {}
    for row in read_csv(METRICS_PATH):
        evaluator = row["evaluator"]
        metric = row["metric"]
        summary.setdefault(evaluator, {})[metric] = {
            "v2": row["v2_value"],
            "v3": row["v3_value"],
            "delta": row["delta"],
        }
    return summary


def build_manifest() -> dict:
    v2_rows = read_csv(DATASET_V2_PATH)
    v3_rows = read_csv(DATASET_V3_PATH)
    decision = validate_freeze_inputs(v2_rows, v3_rows)
    metrics = metrics_summary()
    return {
        "frozen_benchmark_name": "cs_short_answer_dataset_v3_reviewed_benchmark",
        "frozen_benchmark_dataset_path": "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv",
        "rollback_dataset_path": "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv",
        "v3_sha256": file_sha256(DATASET_V3_PATH),
        "v2_sha256": file_sha256(DATASET_V2_PATH),
        "row_count": len(v3_rows),
        "label_distribution": label_distribution(v3_rows),
        "known_limitations": [
            "v3 is no longer class-balanced: MISSING_KEY_CONCEPT has 31 rows and INCORRECT has 49 rows.",
            "v2 remains the rollback baseline and should not be overwritten.",
            "Future alias changes are not included in this frozen benchmark.",
        ],
        "freeze_decision": decision["freeze_decision"],
        "freeze_reason": decision["freeze_decision_rationale"],
        "semantic_metrics_summary": metrics["semantic"],
        "hybrid_metrics_summary": metrics["hybrid"],
        "date_time_generated": datetime.now(timezone.utc).isoformat(),
        "source_decision_documents": [
            "docs/answer_evaluation_human_review_implementation_results.md",
            "docs/answer_evaluation_dataset_v3_evaluation.md",
            "docs/answer_evaluation_benchmark_freeze_decision_gate.md",
            "training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/benchmark_freeze_decision_gate.csv",
        ],
    }


def write_manifest(manifest: dict, path: Path = MANIFEST_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def freeze_benchmark() -> dict:
    manifest = build_manifest()
    write_manifest(manifest)
    return manifest


def main() -> int:
    manifest = freeze_benchmark()
    print("Answer Evaluation Benchmark Frozen")
    print(f"frozen_benchmark_name: {manifest['frozen_benchmark_name']}")
    print(f"frozen_benchmark_dataset_path: {manifest['frozen_benchmark_dataset_path']}")
    print(f"rollback_dataset_path: {manifest['rollback_dataset_path']}")
    print(f"row_count: {manifest['row_count']}")
    print(f"freeze_decision: {manifest['freeze_decision']}")
    print(MANIFEST_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
