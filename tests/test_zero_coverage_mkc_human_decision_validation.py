import csv
from pathlib import Path

from training.answer_evaluation import validate_zero_coverage_mkc_human_decisions as validation


def test_validation_script_creates_required_outputs():
    packet_rows = validation._read_csv(validation.PACKET_PATH)
    template_rows = validation._read_csv(validation.TEMPLATE_PATH)
    outputs = validation.validate_decisions(packet_rows, template_rows)
    output_dir = Path("training/answer_evaluation/analysis/test_zero_coverage_mkc_validation")

    written = validation.write_outputs(outputs, output_dir)

    assert (output_dir / "human_review_decision_validation.csv").exists()
    assert (output_dir / "human_review_decision_summary.csv").exists()
    assert set(written) == {
        "human_review_decision_validation.csv",
        "human_review_decision_summary.csv",
        "approved_label_change_plan.csv",
        "approved_metadata_change_plan.csv",
        "approved_alias_change_plan.csv",
        "blocked_or_unclear_decisions.csv",
    }


def test_validation_accepts_filled_human_review_rows():
    packet_rows = validation._read_csv(validation.PACKET_PATH)
    template_rows = validation._read_csv(validation.TEMPLATE_PATH)
    outputs = validation.validate_decisions(packet_rows, template_rows)

    rows = outputs["human_review_decision_validation.csv"]
    assert rows
    assert len(rows) == 29
    assert all(row["validation_status"] == "valid" for row in rows)
    assert sum(row["safe_to_apply"] == "yes" for row in rows) == 15


def test_validation_detects_invalid_decisions_and_broad_aliases():
    row = {
        "id": "test-1",
        "topic": "Variable",
        "question": "q",
        "reference_answer": "r",
        "student_answer": "s",
        "current_expected_label": "MISSING_KEY_CONCEPT",
        "predicted_label": "INCORRECT",
        "current_score": "0.1",
        "current_key_concepts": "variable name",
        "current_missing_concepts": "value",
        "feedback_hint": "hint",
        "semantic_similarity": "0.1",
        "semantic_baseline_label": "INCORRECT",
        "diagnosis": "metadata_missing_alias_needed",
        "evidence_from_audit": "evidence",
        "proposed_metadata_change_if_any": "",
        "proposed_alias_if_any": "value -> data",
        "possible_review_decision_options": "add_alias_only",
        "recommended_human_question": "question",
    }
    validated = validation.validate_row(
        {
            **row,
            "human_decision": "add_alias_only",
            "reviewed_label": "",
            "approved_key_concepts": "",
            "approved_missing_concepts": "",
            "approved_aliases": "data",
            "reviewer_notes": "",
            "confidence": "low",
        }
    )

    assert validated["validation_status"] == "invalid"
    assert "alias too broad" in validated["validation_issue"]


def test_implementation_plans_match_approved_safe_decisions():
    packet_rows = validation._read_csv(validation.PACKET_PATH)
    template_rows = validation._read_csv(validation.TEMPLATE_PATH)
    outputs = validation.validate_decisions(packet_rows, template_rows)

    assert len(outputs["approved_label_change_plan.csv"]) == 9
    assert len(outputs["approved_metadata_change_plan.csv"]) == 5
    assert len(outputs["approved_alias_change_plan.csv"]) == 1
    assert len(outputs["blocked_or_unclear_decisions.csv"]) == 14
