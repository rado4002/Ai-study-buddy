import json
from pathlib import Path

from training.answer_evaluation import plan_answer_evaluation_integration as plan


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLAN_DOC = PROJECT_ROOT / "docs" / "answer_evaluation_integration_plan.md"


def test_integration_plan_helper_runs_successfully():
    assert plan.main() == 0
    assert plan.OUTPUT_PATH.exists()


def test_integration_summary_references_frozen_benchmark():
    summary = json.loads(plan.OUTPUT_PATH.read_text(encoding="utf-8"))

    assert summary["planning_only"] is True
    assert summary["frozen_benchmark"]["name"] == "cs_short_answer_dataset_v3_reviewed_benchmark"
    assert summary["frozen_benchmark"]["dataset_path"] == "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv"
    assert summary["frozen_benchmark"]["rollback_dataset_path"] == "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv"
    assert summary["frozen_benchmark"]["row_count"] == 240


def test_integration_plan_document_exists_and_covers_required_sections():
    text = PLAN_DOC.read_text(encoding="utf-8")

    required_phrases = [
        "Purpose Of Step 36",
        "Current AI Study Buddy MVP Flow",
        "Current Answer Evaluation Subsystem Flow",
        "Proposed Integrated Workflow",
        "Integration Boundary",
        "Data Contract",
        "UI Behavior Recommendation",
        "Service/API Behavior Recommendation",
        "Database And Persistence Considerations",
        "Testing Plan",
        "Files Likely To Change In Step 37",
        "Files Explicitly Not To Change",
        "Final Recommendation For Step 37",
    ]
    for phrase in required_phrases:
        assert phrase in text


def test_integration_plan_keeps_step36_planning_only():
    text = PLAN_DOC.read_text(encoding="utf-8")

    assert "This is planning only" in text
    assert "Do not change in Step 37 unless a later explicit task says otherwise" in text
    assert "services/answer_evaluation/hybrid_evaluator.py" in text
    assert "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv" in text
