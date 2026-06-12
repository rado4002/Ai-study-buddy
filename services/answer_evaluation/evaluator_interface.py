"""Evaluator contract for student answer evaluation."""

from abc import ABC, abstractmethod

from services.answer_evaluation.models import AnswerEvaluationInput, EvaluationResult


class AnswerEvaluator(ABC):
    """Abstract interface for future answer evaluator implementations."""

    @abstractmethod
    def evaluate(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
        """Evaluate a student answer against a question and reference answer."""
