import hashlib
import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOC_PATH = PROJECT_ROOT / "docs" / "answer_evaluation_integration_design_hardening.md"
JSON_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "integration_plan"
    / "answer_evaluation_integration_design_hardening.json"
)
SCRIPT_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "plan_answer_evaluation_integration.py"
MANIFEST_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "benchmark_freeze"
    / "answer_evaluation_benchmark_manifest.json"
)
PROTECTED_FILES = [
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "concept_coverage.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "hybrid_evaluator.py",
    PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv",
    PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v3.csv",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_design() -> dict:
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def test_design_hardening_script_generates_required_outputs_without_mutating_protected_files():
    before = {path: _sha256(path) for path in PROTECTED_FILES}

    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH)],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert "answer_evaluation_integration_design_hardening.json" in result.stdout
    assert DOC_PATH.exists()
    assert JSON_PATH.exists()
    assert before == {path: _sha256(path) for path in PROTECTED_FILES}


def test_json_includes_exact_integration_point_and_adapter_functions():
    design = _load_design()
    integration_point = design["exact_integration_point"]
    function_names = {item["name"] for item in design["proposed_adapter_functions"]}

    assert integration_point["file"] == "app.py"
    assert integration_point["function"] == "render_quiz_output"
    assert "before save_answer_correction" in integration_point["code_block"]
    assert design["proposed_adapter_file"] == "services/answer_evaluation/quiz_adapter.py"
    assert {
        "build_answer_evaluation_input_from_quiz",
        "evaluate_quiz_answer",
        "map_evaluation_label_to_quiz_status",
        "map_evaluation_result_to_correction_payload",
    }.issubset(function_names)


def test_json_includes_fallback_rules_files_acceptance_criteria_and_tests():
    design = _load_design()

    assert design["fallback_rules"]
    assert any("correct_answer" in rule for rule in design["fallback_rules"])
    assert "services/answer_evaluation/quiz_adapter.py" in design["files_definitely_changed_in_step37"]
    assert "services/quiz.py" in design["files_possibly_changed_in_step37"]
    assert "services/answer_evaluation/hybrid_evaluator.py" in design["files_forbidden_to_change_in_step37"]
    assert "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv" in design["files_forbidden_to_change_in_step37"]
    assert "adapter input construction" in design["test_checklist"]
    assert "fallback path works" in design["step37_acceptance_criteria"]
    assert design["open_questions"]


def test_json_references_frozen_benchmark_artifacts():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    design = _load_design()

    assert design["frozen_benchmark"]["name"] == manifest["frozen_benchmark_name"]
    assert design["frozen_benchmark"]["dataset_path"] == manifest["frozen_benchmark_dataset_path"]
    assert design["frozen_benchmark"]["rollback_dataset_path"] == manifest["rollback_dataset_path"]
    assert design["frozen_benchmark"]["freeze_decision"] == "freeze_v3_now_with_documented_limitations"


def test_document_states_planning_only_and_required_design_details():
    text = DOC_PATH.read_text(encoding="utf-8")

    assert "Step 36B" in text
    assert "planning only" in text
    assert "render_quiz_output" in text
    assert "services/answer_evaluation/quiz_adapter.py" in text
    assert "build_answer_evaluation_input_from_quiz" in text
    assert "Failure And Fallback Behavior" in text
    assert "Step 37 Acceptance Criteria" in text
    assert "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv" in text
    assert "services/answer_evaluation/hybrid_evaluator.py" in text
