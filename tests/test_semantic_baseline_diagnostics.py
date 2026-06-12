import importlib
import sys

import training.answer_evaluation.check_semantic_baseline as diagnostics
import training.answer_evaluation.compare_baselines as comparison
from services.answer_evaluation import AnswerEvaluationInput, EvaluationLabel, SimilarityAnswerEvaluator
from training.answer_evaluation.evaluate_baseline import PROTOTYPE_DATASET_PATH, load_dataset


class FailingModel:
    def __init__(self, model_name):
        raise RuntimeError("local model missing")


class EncodingModel:
    def __init__(self, model_name):
        self.model_name = model_name

    def encode(self, texts, convert_to_numpy=True):
        return [[1.0, 0.0], [0.5, 0.5]]


class SemanticUnavailableEvaluator:
    def __init__(self, use_semantic_model=False):
        self.use_semantic_model = use_semantic_model

    def evaluate(self, input_data):
        return SimilarityAnswerEvaluator(use_semantic_model=False).evaluate(input_data)

    def _calculate_semantic_similarity(self, reference_answer, student_answer):
        return None


def test_diagnostic_handles_missing_model_gracefully():
    result = diagnostics.run_semantic_diagnostic(sentence_transformer_cls=FailingModel)

    assert result["package_imported"] is True
    assert result["model_loaded"] is False
    assert "model load failed" in result["error"]
    assert result["suggestions"]


def test_diagnostic_reports_encoding_success_with_injected_model():
    result = diagnostics.run_semantic_diagnostic(sentence_transformer_cls=EncodingModel)

    assert result["model_loaded"] is True
    assert result["encoded"] is True
    assert result["cosine_similarity"] is not None


def test_no_model_loads_at_import_time():
    sys.modules.pop("sentence_transformers", None)

    importlib.reload(diagnostics)

    assert "sentence_transformers" not in sys.modules


def test_lexical_fallback_still_works():
    evaluator = SimilarityAnswerEvaluator(use_semantic_model=False)
    result = evaluator.evaluate(
        AnswerEvaluationInput(
            question="What order does a stack use?",
            reference_answer="A stack follows LIFO.",
            student_answer="A stack follows LIFO.",
        )
    )

    assert result.label == EvaluationLabel.CORRECT


def test_semantic_failure_does_not_break_comparison_script(monkeypatch):
    monkeypatch.setattr(comparison, "SimilarityAnswerEvaluator", SemanticUnavailableEvaluator)

    result = comparison.compare_baselines(load_dataset(PROTOTYPE_DATASET_PATH)[:2])

    assert result["lexical"]["total_examples"] == 2
    assert result["semantic_available"] is False
    assert result["semantic"] is None
