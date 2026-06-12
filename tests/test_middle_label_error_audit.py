import csv
from pathlib import Path

from services.answer_evaluation.models import (
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from training.answer_evaluation import analyze_middle_label_errors as audit
from training.answer_evaluation.evaluate_baseline import load_dataset


class FixedSemanticEvaluator:
    def evaluate(self, input_data):
        return EvaluationResult(
            label=EvaluationLabel.INCORRECT,
            score=0.5,
            confidence=ConfidenceLevel.MEDIUM,
            diagnosis="fixed",
            feedback="fixed",
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=0.5,
        )


def test_middle_label_audit_creates_required_outputs():
    rows = load_dataset(audit.DEFAULT_DATASET_PATH)[:12]
    predictions = audit.build_middle_label_prediction_rows(rows, FixedSemanticEvaluator())
    action_rows = audit.build_next_action_rows(predictions)
    output_dir = Path("training/answer_evaluation/analysis/test_middle_label_audit")

    outputs = audit.write_outputs(predictions, action_rows, output_dir)

    assert (output_dir / "middle_label_predictions.csv").exists()
    assert (output_dir / "middle_label_errors.csv").exists()
    assert (output_dir / "middle_label_next_action_summary.csv").exists()
    assert set(outputs) == {
        "middle_label_predictions.csv",
        "middle_label_errors.csv",
        "partial_vs_missing_confusions.csv",
        "missing_vs_incorrect_confusions.csv",
        "partial_vs_incorrect_confusions.csv",
        "middle_label_dataset_review_candidates.csv",
        "middle_label_next_action_summary.csv",
    }


def test_middle_label_output_rows_include_expected_and_predicted_labels():
    rows = load_dataset(audit.DEFAULT_DATASET_PATH)[:12]
    predictions = audit.build_middle_label_prediction_rows(rows, FixedSemanticEvaluator())
    action_rows = audit.build_next_action_rows(predictions)
    output_dir = Path("training/answer_evaluation/analysis/test_middle_label_fields")

    outputs = audit.write_outputs(predictions, action_rows, output_dir)

    with outputs["middle_label_predictions.csv"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "expected_label" in reader.fieldnames
        assert "predicted_label" in reader.fieldnames


def test_middle_label_primary_actions_are_allowed():
    rows = load_dataset(audit.DEFAULT_DATASET_PATH)[:24]
    predictions = audit.build_middle_label_prediction_rows(rows, FixedSemanticEvaluator())
    action_rows = audit.build_next_action_rows(predictions)

    assert action_rows
    for row in action_rows:
        assert row["primary_action"] in audit.ALLOWED_ACTIONS
