import csv
from pathlib import Path

from services.answer_evaluation.models import (
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from training.answer_evaluation import triage_selected_hybrid_errors as triage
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


def test_triage_script_loads_v2_dataset():
    rows = load_dataset(triage.DATASET_PATH)

    assert len(rows) == 240


def test_prediction_rows_include_required_fields():
    rows = load_dataset(triage.DATASET_PATH)[:3]

    predictions = triage.build_prediction_rows(rows, FixedSemanticEvaluator())

    assert predictions
    assert "policy_name" in predictions[0]
    assert "expected_label" in predictions[0]
    assert "predicted_label" in predictions[0]
    assert "final_decision_rule" in predictions[0]


def test_triage_rows_include_valid_primary_cause():
    rows = load_dataset(triage.DATASET_PATH)[:12]
    predictions = triage.build_prediction_rows(rows, FixedSemanticEvaluator())

    triage_rows = triage.build_triage_rows(predictions)

    assert triage_rows
    for row in triage_rows:
        assert row["primary_cause"] in triage.CAUSE_CATEGORIES
        assert "suggested_action" in row


def test_triage_outputs_are_created():
    rows = load_dataset(triage.DATASET_PATH)[:12]
    predictions = triage.build_prediction_rows(rows, FixedSemanticEvaluator())
    triage_rows = triage.build_triage_rows(predictions)
    output_dir = Path("training/answer_evaluation/analysis/test_selected_hybrid_triage")

    outputs = triage.write_outputs(predictions, triage_rows, output_dir)

    assert (output_dir / "boundary_confusions.csv").exists()
    assert (output_dir / "triage_action_candidates.csv").exists()
    assert set(outputs) == {
        "selected_hybrid_predictions.csv",
        "selected_hybrid_errors.csv",
        "boundary_confusions.csv",
        "false_offtopic_related_answers.csv",
        "missing_concept_failures.csv",
        "partial_correct_failures.csv",
        "correct_paraphrase_failures.csv",
        "triage_action_candidates.csv",
    }
    with outputs["triage_action_candidates.csv"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "primary_cause" in reader.fieldnames


def test_triage_handles_missing_optional_trace_fields_safely():
    row = {
        "expected_label": EvaluationLabel.CORRECT.value,
        "predicted_label": EvaluationLabel.OFF_TOPIC.value,
        "semantic_similarity": "",
        "semantic_baseline_label": "",
        "lexical_similarity": "",
        "concept_coverage_ratio": "",
        "present_concepts": "",
        "misconception_detected": "false",
    }

    classified = triage.classify_error(row)

    assert classified["primary_cause"] in triage.CAUSE_CATEGORIES
