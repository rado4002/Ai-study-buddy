import csv
from pathlib import Path

import training.answer_evaluation.compare_hybrid_policies as policy_comparison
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


def test_compare_hybrid_policies_evaluates_all_policies(monkeypatch):
    monkeypatch.setattr(
        policy_comparison,
        "_semantic_evaluator_for_run",
        lambda: (FixedSemanticEvaluator(), True),
    )
    rows = load_dataset(policy_comparison.DEFAULT_DATASET_PATH)[:12]

    comparison = policy_comparison.compare_policies(rows)

    assert set(comparison["policies"]) == set(policy_comparison.HYBRID_POLICIES)
    for metrics in comparison["policies"].values():
        assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
        assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_compare_hybrid_policies_creates_csv_outputs(monkeypatch):
    monkeypatch.setattr(
        policy_comparison,
        "_semantic_evaluator_for_run",
        lambda: (FixedSemanticEvaluator(), True),
    )
    rows = load_dataset(policy_comparison.DEFAULT_DATASET_PATH)[:12]
    comparison = policy_comparison.compare_policies(rows)

    output_dir = Path("training/answer_evaluation/analysis/test_policy_exports")
    outputs = policy_comparison.write_policy_csvs(comparison, output_dir)

    assert outputs["comparison"].exists()
    assert outputs["error_summary"].exists()
    with outputs["comparison"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "policy" in reader.fieldnames
        assert "missing_key_concept_f1" in reader.fieldnames
    with outputs["error_summary"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "false_missing_key_concept" in reader.fieldnames
        assert "correct_answers_downgraded" in reader.fieldnames


def test_format_policy_report_includes_all_labels(monkeypatch):
    monkeypatch.setattr(
        policy_comparison,
        "_semantic_evaluator_for_run",
        lambda: (FixedSemanticEvaluator(), True),
    )
    rows = load_dataset(policy_comparison.DEFAULT_DATASET_PATH)[:12]
    comparison = policy_comparison.compare_policies(rows)

    report = policy_comparison.format_policy_comparison_report(
        policy_comparison.DEFAULT_DATASET_PATH,
        comparison,
    )

    for label in BASELINE_LABELS:
        assert label in report
    assert "Focused error summary:" in report
