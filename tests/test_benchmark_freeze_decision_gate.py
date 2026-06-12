import csv
import hashlib
from pathlib import Path

import pytest

from training.answer_evaluation import benchmark_freeze_decision_gate as gate


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROTECTED_FILES = [
    PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv",
    PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v3.csv",
    PROJECT_ROOT / "services" / "answer_evaluation" / "concept_coverage.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "hybrid_evaluator.py",
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "prompts.py",
    PROJECT_ROOT / "database.py",
]


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


@pytest.fixture(scope="module")
def decision_gate_run():
    before_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    exit_code = gate.main()
    after_hashes = {path: _hash(path) for path in PROTECTED_FILES}
    rows = _read_csv(gate.DECISION_OUTPUT_PATH)
    values = {row["metric"]: row["value"] for row in rows}
    document = gate.DECISION_DOC_PATH.read_text(encoding="utf-8")
    return {
        "exit_code": exit_code,
        "before_hashes": before_hashes,
        "after_hashes": after_hashes,
        "values": values,
        "document": document,
    }


def test_benchmark_freeze_decision_gate_runs_successfully(decision_gate_run):
    assert decision_gate_run["exit_code"] == 0
    assert gate.DECISION_OUTPUT_PATH.exists()
    assert gate.DECISION_DOC_PATH.exists()


def test_gate_does_not_modify_datasets_or_source_files(decision_gate_run):
    assert decision_gate_run["after_hashes"] == decision_gate_run["before_hashes"]


def test_semantic_availability_is_reported_clearly(decision_gate_run):
    values = decision_gate_run["values"]

    assert values["semantic_available"] in {"true", "false"}
    assert values["semantic_metrics_produced"] in {"true", "false"}
    assert values["semantic_availability_note"]


def test_valid_freeze_decision_is_produced(decision_gate_run):
    assert decision_gate_run["values"]["freeze_decision"] in gate.ALLOWED_FREEZE_DECISIONS


def test_document_explicitly_reports_unavailable_semantic_metrics_if_needed(decision_gate_run):
    values = decision_gate_run["values"]
    document = decision_gate_run["document"]

    if values["semantic_metrics_produced"] == "false":
        assert "Semantic metrics were not produced" in document
    else:
        assert "Semantic metrics were produced" in document


def test_step_35_recommendation_is_present(decision_gate_run):
    assert decision_gate_run["values"]["step_35_recommendation"]
    assert "Recommendation For Step 35" in decision_gate_run["document"]
