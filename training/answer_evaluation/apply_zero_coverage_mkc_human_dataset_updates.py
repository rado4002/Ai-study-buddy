"""Create dataset v3 with approved Step 33A human-review dataset changes only."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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
DEFERRED_PATH = PLAN_DIR / "deferred_decisions.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def safe_rows_by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in rows if row.get("safe_to_apply", "") == "yes"}


def build_v3_rows(
    dataset_rows: list[dict[str, str]],
    label_patch_rows: list[dict[str, str]],
    metadata_patch_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, int]]:
    label_patches = safe_rows_by_id(label_patch_rows)
    metadata_patches = safe_rows_by_id(metadata_patch_rows)
    v3_rows = []
    label_changes = 0
    metadata_changes = 0

    for source_row in dataset_rows:
        row = dict(source_row)
        row_id = row["id"]
        if row_id in label_patches:
            patch = label_patches[row_id]
            if row["label"] != patch["current_label"]:
                raise ValueError(f"Label patch current_label mismatch for {row_id}")
            row["label"] = patch["approved_label"]
            label_changes += 1
        if row_id in metadata_patches:
            patch = metadata_patches[row_id]
            if row["key_concepts"] != patch["current_key_concepts"]:
                raise ValueError(f"Metadata patch current_key_concepts mismatch for {row_id}")
            if row["missing_concepts"] != patch["current_missing_concepts"]:
                raise ValueError(f"Metadata patch current_missing_concepts mismatch for {row_id}")
            row["key_concepts"] = patch["approved_key_concepts"]
            row["missing_concepts"] = patch["approved_missing_concepts"]
            metadata_changes += 1
        v3_rows.append(row)

    return v3_rows, {
        "label_changes": label_changes,
        "metadata_changes": metadata_changes,
        "alias_changes": 0,
    }


def create_dataset_v3() -> dict[str, int]:
    dataset_rows = read_csv(DATASET_V2_PATH)
    label_patch_rows = read_csv(LABEL_PATCH_PATH)
    metadata_patch_rows = read_csv(METADATA_PATCH_PATH)
    deferred_rows = read_csv(DEFERRED_PATH)
    v3_rows, counts = build_v3_rows(dataset_rows, label_patch_rows, metadata_patch_rows)
    fieldnames = list(dataset_rows[0].keys()) if dataset_rows else []
    write_csv(DATASET_V3_PATH, v3_rows, fieldnames)
    return {
        **counts,
        "source_rows": len(dataset_rows),
        "output_rows": len(v3_rows),
        "deferred_rows": len(deferred_rows),
    }


def main() -> int:
    counts = create_dataset_v3()
    print("Step 33A Dataset Version Created")
    for key, value in counts.items():
        print(f"{key}: {value}")
    print(DATASET_V3_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
