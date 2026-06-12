import importlib
import sys

import training.answer_evaluation.compare_baselines as comparison_module
from training.answer_evaluation.evaluate_baseline import BASELINE_LABELS, PROTOTYPE_DATASET_PATH, load_dataset


class AlwaysCorrectEvaluator:
    def __init__(self, use_semantic_model=False):
        self.use_semantic_model = use_semantic_model

    def evaluate(self, input_data):
        from services.answer_evaluation.models import (
            ConfidenceLevel,
            EvaluationLabel,
            EvaluationResult,
            EvaluatorType,
        )

        return EvaluationResult(
            label=EvaluationLabel.CORRECT,
            score=1.0,
            confidence=ConfidenceLevel.HIGH,
            diagnosis="test",
            feedback="test",
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=1.0,
        )

    def _calculate_semantic_similarity(self, reference_answer, student_answer):
        return 1.0


class SemanticUnavailableEvaluator(AlwaysCorrectEvaluator):
    def _calculate_semantic_similarity(self, reference_answer, student_answer):
        return None


def test_comparison_result_includes_lexical_key(monkeypatch):
    monkeypatch.setattr(comparison_module, "SimilarityAnswerEvaluator", AlwaysCorrectEvaluator)

    result = comparison_module.compare_baselines(load_dataset(PROTOTYPE_DATASET_PATH)[:2])

    assert "lexical" in result
    assert result["lexical"]["total_examples"] == 2


def test_parse_args_accepts_dataset_path():
    args = comparison_module.parse_args(
        ["--dataset", "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv"]
    )

    assert str(args.dataset).endswith("cs_short_answer_dataset_v2.csv")


def test_semantic_unavailable_case_is_handled_gracefully(monkeypatch):
    monkeypatch.setattr(comparison_module, "SimilarityAnswerEvaluator", SemanticUnavailableEvaluator)

    result = comparison_module.compare_baselines(load_dataset(PROTOTYPE_DATASET_PATH)[:2])

    assert result["semantic_available"] is False
    assert result["semantic"] is None
    assert "could not load" in result["semantic_error"]


def test_no_model_loads_at_import_time():
    sys.modules.pop("sentence_transformers", None)

    importlib.reload(comparison_module)

    assert "sentence_transformers" not in sys.modules


def test_all_six_labels_appear_in_comparison_metrics(monkeypatch):
    monkeypatch.setattr(comparison_module, "SimilarityAnswerEvaluator", AlwaysCorrectEvaluator)

    result = comparison_module.compare_baselines(load_dataset(PROTOTYPE_DATASET_PATH)[:3])

    assert set(result["lexical"]["per_label_metrics"]) == set(BASELINE_LABELS)
    assert result["semantic_available"] is True
    assert set(result["semantic"]["per_label_metrics"]) == set(BASELINE_LABELS)
