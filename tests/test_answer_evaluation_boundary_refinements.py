import csv
from pathlib import Path

import training.answer_evaluation.compare_hybrid_boundary_refinements as boundary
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


def test_boundary_refinement_candidates_run(monkeypatch):
    monkeypatch.setattr(boundary, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(boundary.DEFAULT_DATASET_PATH)[:12]

    comparison = boundary.compare_candidates(rows)

    assert set(comparison) == set(boundary.BOUNDARY_REFINEMENT_CANDIDATES)
    for metrics in comparison.values():
        assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
        assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_boundary_refinement_outputs_are_created(monkeypatch):
    monkeypatch.setattr(boundary, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(boundary.DEFAULT_DATASET_PATH)[:12]
    comparison = boundary.compare_candidates(rows)
    output_dir = Path("training/answer_evaluation/analysis/test_boundary_refinements")

    outputs = boundary.write_comparison_csvs(comparison, output_dir)

    assert outputs["comparison"].exists()
    assert outputs["error_summary"].exists()
    with outputs["comparison"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "candidate" in reader.fieldnames
        assert "missing_key_concept_f1" in reader.fieldnames
    with outputs["error_summary"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "false_offtopic_related" in reader.fieldnames
        assert "misconception_to_incorrect" in reader.fieldnames


def test_boundary_refinement_report_includes_focused_errors(monkeypatch):
    monkeypatch.setattr(boundary, "_semantic_evaluator_for_run", lambda: FixedSemanticEvaluator())
    rows = load_dataset(boundary.DEFAULT_DATASET_PATH)[:12]
    comparison = boundary.compare_candidates(rows)

    report = boundary.format_report(comparison)

    assert "Hybrid Boundary Refinement Comparison" in report
    assert "Focused errors:" in report
    for candidate in boundary.BOUNDARY_REFINEMENT_CANDIDATES:
        assert candidate in report
