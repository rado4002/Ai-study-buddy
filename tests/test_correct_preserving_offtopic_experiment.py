import csv
from pathlib import Path

import training.answer_evaluation.analyze_offtopic_candidate_regressions as delta
import training.answer_evaluation.compare_correct_preserving_offtopic_policies as correct_preserving
from services.answer_evaluation.models import (
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from training.answer_evaluation.evaluate_baseline import BASELINE_LABELS, load_dataset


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


def test_delta_analysis_script_creates_outputs(monkeypatch):
    monkeypatch.setattr(delta, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(delta.DEFAULT_DATASET_PATH)[:12]
    delta_rows = delta.build_delta_rows(rows, FixedSemanticEvaluator(), [delta.OFF_TOPIC_STRICT_UNRELATED_V2_POLICY])
    output_dir = Path("training/answer_evaluation/analysis/test_offtopic_delta")

    outputs = delta.write_delta_outputs(delta_rows, output_dir)

    assert outputs["delta_analysis"].exists()
    assert outputs["rescued_related_answers"].exists()
    assert outputs["correct_regressions"].exists()
    assert outputs["tradeoff_summary"].exists()
    with outputs["delta_analysis"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "candidate_decision_rule" in reader.fieldnames
        assert "likely_reason" in reader.fieldnames


def test_correct_preserving_candidates_run(monkeypatch):
    monkeypatch.setattr(correct_preserving, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(correct_preserving.DEFAULT_DATASET_PATH)[:12]

    comparison = correct_preserving.compare_candidates(rows)

    assert set(comparison) == set(correct_preserving.CORRECT_PRESERVING_CANDIDATES)
    for metrics in comparison.values():
        assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
        assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_correct_preserving_outputs_are_created(monkeypatch):
    monkeypatch.setattr(correct_preserving, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(correct_preserving.DEFAULT_DATASET_PATH)[:12]
    comparison = correct_preserving.compare_candidates(rows)
    output_dir = Path("training/answer_evaluation/analysis/test_correct_preserving")

    outputs = correct_preserving.write_comparison_csvs(comparison, output_dir)

    assert outputs["comparison"].exists()
    assert outputs["error_summary"].exists()
    with outputs["comparison"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "correct_f1" in reader.fieldnames
        assert "passes_hard_gates" in reader.fieldnames
    with outputs["error_summary"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "correct_regression_count" in reader.fieldnames
        assert "missing_key_concept_to_offtopic" in reader.fieldnames


def test_selection_keeps_current_default_when_no_candidate_passes_gates():
    comparison = {
        correct_preserving.CURRENT_BEST_CONTROL: {
            "candidate": correct_preserving.CURRENT_BEST_CONTROL,
            "accuracy": 0.504,
            "total_errors": 119,
            "false_offtopic_related": 48,
            "per_label_metrics": {
                label: {"precision": 1.0, "recall": 1.0, "f1": 1.0}
                for label in BASELINE_LABELS
            },
        },
        "failing_candidate": {
            "candidate": "failing_candidate",
            "accuracy": 0.520,
            "total_errors": 115,
            "false_offtopic_related": 13,
            "per_label_metrics": {
                label: {"precision": 1.0, "recall": 1.0, "f1": 1.0}
                for label in BASELINE_LABELS
            },
        },
    }
    comparison["failing_candidate"]["per_label_metrics"][EvaluationLabel.CORRECT.value]["f1"] = 0.49

    selected = correct_preserving.select_best_candidate(comparison)

    assert selected == correct_preserving.CURRENT_BEST_CONTROL
