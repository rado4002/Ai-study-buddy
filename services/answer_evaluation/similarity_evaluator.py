"""Baseline similarity evaluator for student answers."""

from difflib import SequenceMatcher
import math
import re
from functools import lru_cache
from typing import Iterable

from services.answer_evaluation.evaluator_interface import AnswerEvaluator
from services.answer_evaluation.models import (
    AnswerEvaluationInput,
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)


DEFAULT_SEMANTIC_MODEL_NAME = "all-MiniLM-L6-v2"


_RESULT_TEXT = {
    EvaluationLabel.CORRECT: (
        "The student answer is close to the reference answer.",
        "Good answer. Your response matches the main idea.",
    ),
    EvaluationLabel.PARTIALLY_CORRECT: (
        "The answer is related but may be incomplete.",
        "Your answer is on the right track, but it may miss an important detail.",
    ),
    EvaluationLabel.INCORRECT: (
        "The answer has weak similarity to the reference answer.",
        "Your answer does not match the expected idea well. Review the key concept and try again.",
    ),
    EvaluationLabel.OFF_TOPIC: (
        "The answer appears unrelated to the reference answer.",
        "Your answer seems off-topic. Re-read the question and answer based on the expected concept.",
    ),
}


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().split())


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _token_overlap(reference_answer: str, student_answer: str) -> float:
    reference_tokens = _tokens(reference_answer)
    student_tokens = _tokens(student_answer)
    if not reference_tokens or not student_tokens:
        return 0.0
    return len(reference_tokens & student_tokens) / len(reference_tokens | student_tokens)


@lru_cache(maxsize=1)
def _load_semantic_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def _cosine_similarity(left: Iterable[float], right: Iterable[float]) -> float:
    left_values = [float(value) for value in left]
    right_values = [float(value) for value in right]
    dot_product = sum(left_value * right_value for left_value, right_value in zip(left_values, right_values))
    left_norm = math.sqrt(sum(value * value for value in left_values))
    right_norm = math.sqrt(sum(value * value for value in right_values))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot_product / (left_norm * right_norm)))


class SimilarityAnswerEvaluator(AnswerEvaluator):
    """Evaluate answers with a baseline similarity score."""

    def __init__(
        self,
        use_semantic_model: bool = False,
        model_name: str = DEFAULT_SEMANTIC_MODEL_NAME,
    ) -> None:
        self.use_semantic_model = use_semantic_model
        self.model_name = model_name

    def evaluate(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
        """Evaluate a student answer against the reference answer."""
        similarity = self._calculate_similarity(
            input_data.reference_answer,
            input_data.student_answer,
        )
        label, confidence = self._label_from_similarity(similarity)
        return self._build_result(label, confidence, similarity)

    def _calculate_similarity(self, reference_answer: str, student_answer: str) -> float:
        if self.use_semantic_model:
            semantic_similarity = self._calculate_semantic_similarity(
                reference_answer,
                student_answer,
            )
            if semantic_similarity is not None:
                return semantic_similarity
        return self._calculate_baseline_fallback_similarity(reference_answer, student_answer)

    def _calculate_semantic_similarity(
        self,
        reference_answer: str,
        student_answer: str,
    ) -> float | None:
        try:
            model = _load_semantic_model(self.model_name)
            embeddings = model.encode([reference_answer, student_answer], convert_to_numpy=True)
        except Exception:
            return None
        return _cosine_similarity(embeddings[0], embeddings[1])

    def _calculate_baseline_fallback_similarity(
        self,
        reference_answer: str,
        student_answer: str,
    ) -> float:
        sequence_score = SequenceMatcher(
            None,
            _normalize_text(reference_answer),
            _normalize_text(student_answer),
        ).ratio()
        overlap_score = _token_overlap(reference_answer, student_answer)
        return round(max(sequence_score, overlap_score), 4)

    def _label_from_similarity(self, similarity: float) -> tuple[EvaluationLabel, ConfidenceLevel]:
        if similarity >= 0.85:
            return EvaluationLabel.CORRECT, ConfidenceLevel.HIGH
        if similarity >= 0.65:
            return EvaluationLabel.PARTIALLY_CORRECT, ConfidenceLevel.MEDIUM
        if similarity >= 0.35:
            return EvaluationLabel.INCORRECT, ConfidenceLevel.MEDIUM
        return EvaluationLabel.OFF_TOPIC, ConfidenceLevel.HIGH

    def _build_result(
        self,
        label: EvaluationLabel,
        confidence: ConfidenceLevel,
        similarity: float,
    ) -> EvaluationResult:
        diagnosis, feedback = _RESULT_TEXT[label]
        return EvaluationResult(
            label=label,
            score=similarity,
            confidence=confidence,
            diagnosis=diagnosis,
            feedback=feedback,
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=similarity,
            missing_concepts=[],
            misconception_detected=False,
        )
