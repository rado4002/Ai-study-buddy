import hashlib
import json
from pathlib import Path

import pytest

from training.answer_evaluation import freeze_answer_evaluation_benchmark as freeze


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROTECTED_FILES = [
    freeze.DATASET_V2_PATH,
    freeze.DATASET_V3_PATH,
    PROJECT_ROOT / "services" / "answer_evaluation" / "concept_coverage.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "hybrid_evaluator.py",
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "prompts.py",
    PROJECT_ROOT / "database.py",
]


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def freeze_run():
    before_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    exit_code = freeze.main()
    after_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    manifest = json.loads(freeze.MANIFEST_PATH.read_text(encoding="utf-8"))
    return {
        "exit_code": exit_code,
        "before_hashes": before_hashes,
        "after_hashes": after_hashes,
        "manifest": manifest,
    }


def test_freeze_script_runs_successfully(freeze_run):
    assert freeze_run["exit_code"] == 0


def test_manifest_is_created(freeze_run):
    assert freeze.MANIFEST_PATH.exists()


def test_manifest_points_to_frozen_v3_and_rollback_v2(freeze_run):
    manifest = freeze_run["manifest"]

    assert manifest["frozen_benchmark_dataset_path"] == "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv"
    assert manifest["rollback_dataset_path"] == "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv"


def test_manifest_row_counts_and_identifier_checks_are_valid(freeze_run):
    manifest = freeze_run["manifest"]
    v2_rows = freeze.read_csv(freeze.DATASET_V2_PATH)
    v3_rows = freeze.read_csv(freeze.DATASET_V3_PATH)

    assert manifest["row_count"] == 240
    assert len(v2_rows) == 240
    assert len(v3_rows) == 240
    assert [row["id"] for row in v2_rows] == [row["id"] for row in v3_rows]


def test_detected_changes_remain_exactly_scoped(freeze_run):
    integrity = freeze.metric_values(freeze.DATASET_INTEGRITY_PATH)

    assert integrity["label_changed_rows"] == "9"
    assert integrity["metadata_changed_rows"] == "5"
    assert integrity["alias_changes"] == "0"


def test_deferred_rows_remain_unchanged(freeze_run):
    deferred_rows = freeze.read_csv(freeze.DEFERRED_ROWS_PATH)

    assert len(deferred_rows) == 14
    assert all(row["unchanged"] == "true" for row in deferred_rows)


def test_manifest_stores_valid_sha256_hashes(freeze_run):
    manifest = freeze_run["manifest"]

    assert len(manifest["v2_sha256"]) == 64
    assert len(manifest["v3_sha256"]) == 64
    assert manifest["v2_sha256"] == freeze.file_sha256(freeze.DATASET_V2_PATH)
    assert manifest["v3_sha256"] == freeze.file_sha256(freeze.DATASET_V3_PATH)


def test_manifest_freeze_decision_is_final_step_34b_decision(freeze_run):
    assert freeze_run["manifest"]["freeze_decision"] == "freeze_v3_now_with_documented_limitations"


def test_freeze_documentation_exists(freeze_run):
    assert (PROJECT_ROOT / "docs" / "answer_evaluation_benchmark_freeze.md").exists()


def test_freeze_script_does_not_modify_datasets_or_source_files(freeze_run):
    assert freeze_run["after_hashes"] == freeze_run["before_hashes"]
