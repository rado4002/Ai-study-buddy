import csv
from pathlib import Path

from services.answer_evaluation.models import (
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from training.answer_evaluation import compare_missing_incorrect_boundary as comparison
from training.answer_evaluation.evaluate_baseline import load_dataset


class FixedSemanticEvaluator:
    def evaluate(self, input_data):
        return EvaluationResult(
            label=EvaluationLabel.INCORRECT,
            score=0.55,
            confidence=ConfidenceLevel.MEDIUM,
            diagnosis="fixed",
            feedback="fixed",
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=0.55,
        )


def test_missing_incorrect_boundary_comparison_creates_outputs():
    rows = load_dataset(comparison.DEFAULT_DATASET_PATH)[:12]
    results = comparison.compare_candidates(rows, FixedSemanticEvaluator())
    output_dir = Path("training/answer_evaluation/analysis/test_missing_incorrect_boundary")

    outputs = comparison.write_comparison_outputs(
        results,
        semantic_available=True,
        comparison_path=output_dir / "comparison.csv",
        error_summary_path=output_dir / "error_summary.csv",
    )

    assert outputs["comparison"].exists()
    assert outputs["error_summary"].exists()
    with outputs["comparison"].open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert "missing_key_concept_to_incorrect" in reader.fieldnames
        assert "incorrect_to_missing_key_concept" in reader.fieldnames
