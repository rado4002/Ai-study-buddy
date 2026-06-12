import csv
import hashlib
from pathlib import Path

import pytest

from training.answer_evaluation import evaluate_dataset_v3_against_v2 as evaluation


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROTECTED_FILES = [
    evaluation.DATASET_V2_PATH,
    evaluation.DATASET_V3_PATH,
    PROJECT_ROOT / "services" / "answer_evaluation" / "concept_coverage.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "hybrid_evaluator.py",
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "prompts.py",
    PROJECT_ROOT / "database.py",
]
EXPECTED_OUTPUTS = {
    "dataset_integrity.csv",
    "row_changes.csv",
    "label_distribution_comparison.csv",
    "class_balance_comparison.csv",
    "evaluator_metrics_comparison.csv",
    "per_label_metrics_comparison.csv",
    "confusion_matrix_comparison.csv",
    "label_changed_rows_analysis.csv",
    "metadata_changed_rows_analysis.csv",
    "deferred_rows_integrity.csv",
    "recommendation_summary.csv",
}


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


@pytest.fixture(scope="module")
def step34_run():
    before_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    exit_code = evaluation.main()
    after_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    return {
        "exit_code": exit_code,
        "before_hashes": before_hashes,
        "after_hashes": after_hashes,
    }


def test_step34_evaluation_script_runs_successfully(step34_run):
    assert step34_run["exit_code"] == 0


def test_v2_and_v3_row_counts_and_identifiers_match(step34_run):
    rows = _read_csv(evaluation.OUTPUT_DIR / "dataset_integrity.csv")
    metrics = {row["metric"]: row["value"] for row in rows}

    assert metrics["v2_row_count"] == "240"
    assert metrics["v3_row_count"] == "240"
    assert metrics["row_count_match"] == "true"
    assert metrics["stable_identifiers_match"] == "true"


def test_exact_change_counts_are_detected(step34_run):
    rows = _read_csv(evaluation.OUTPUT_DIR / "dataset_integrity.csv")
    metrics = {row["metric"]: row["value"] for row in rows}

    assert metrics["changed_rows"] == "14"
    assert metrics["label_changed_rows"] == "9"
    assert metrics["metadata_changed_rows"] == "5"
    assert metrics["alias_changes"] == "0"


def test_deferred_rows_remain_unchanged(step34_run):
    rows = _read_csv(evaluation.OUTPUT_DIR / "deferred_rows_integrity.csv")

    assert len(rows) == 14
    assert all(row["unchanged"] == "true" for row in rows)


def test_evaluation_output_files_are_created(step34_run):
    existing = {path.name for path in evaluation.OUTPUT_DIR.iterdir() if path.is_file()}

    assert EXPECTED_OUTPUTS.issubset(existing)


def test_step34_does_not_mutate_datasets_or_source_files(step34_run):
    assert step34_run["after_hashes"] == step34_run["before_hashes"]
