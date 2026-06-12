import csv
from pathlib import Path

import training.answer_evaluation.compare_offtopic_boundary_policies as offtopic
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


def test_offtopic_boundary_candidates_run(monkeypatch):
    monkeypatch.setattr(offtopic, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(offtopic.DEFAULT_DATASET_PATH)[:12]

    comparison = offtopic.compare_candidates(rows)

    assert set(comparison) == set(offtopic.OFFTOPIC_BOUNDARY_CANDIDATES)
    for metrics in comparison.values():
        assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
        assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_offtopic_boundary_outputs_are_created(monkeypatch):
    monkeypatch.setattr(offtopic, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(offtopic.DEFAULT_DATASET_PATH)[:12]
    comparison = offtopic.compare_candidates(rows)
    output_dir = Path("training/answer_evaluation/analysis/test_offtopic_policies")

    outputs = offtopic.write_comparison_csvs(comparison, output_dir)

    assert outputs["comparison"].exists()
    assert outputs["error_summary"].exists()
    with outputs["comparison"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "candidate" in reader.fieldnames
        assert "off_topic_recall" in reader.fieldnames
    with outputs["error_summary"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "false_offtopic_related" in reader.fieldnames
        assert "missing_key_concept_to_offtopic" in reader.fieldnames


def test_offtopic_boundary_report_includes_candidates(monkeypatch):
    monkeypatch.setattr(offtopic, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(offtopic.DEFAULT_DATASET_PATH)[:12]
    comparison = offtopic.compare_candidates(rows)

    report = offtopic.format_report(comparison)

    assert "OFF_TOPIC Boundary Policy Comparison" in report
    assert "Focused OFF_TOPIC errors:" in report
    for candidate in offtopic.OFFTOPIC_BOUNDARY_CANDIDATES:
        assert candidate in report
