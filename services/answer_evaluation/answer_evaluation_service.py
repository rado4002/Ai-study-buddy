"""Service entry point for student answer evaluation."""

from services.answer_evaluation.evaluator_interface import AnswerEvaluator
from services.answer_evaluation.feedback_generator import FeedbackGenerator
from services.answer_evaluation.models import AnswerEvaluationInput, EvaluationResult
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator


class AnswerEvaluationService:
    """Compose an answer evaluator with deterministic feedback generation."""

    def __init__(
        self,
        evaluator: AnswerEvaluator | None = None,
        feedback_generator: FeedbackGenerator | None = None,
    ) -> None:
        self.evaluator = evaluator or SimilarityAnswerEvaluator()
        self.feedback_generator = feedback_generator or FeedbackGenerator()

    def evaluate_answer(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
        """Evaluate an answer and return a result with centralized feedback."""
        evaluator_result = self.evaluator.evaluate(input_data)
        feedback = self.feedback_generator.generate_feedback(
            label=evaluator_result.label,
            score=evaluator_result.score,
            missing_concepts=evaluator_result.missing_concepts,
            misconception_detected=evaluator_result.misconception_detected,
            learning_level=input_data.learning_level,
        )
        return EvaluationResult(
            label=evaluator_result.label,
            score=evaluator_result.score,
            confidence=evaluator_result.confidence,
            diagnosis=evaluator_result.diagnosis,
            feedback=feedback,
            evaluator_type=evaluator_result.evaluator_type,
            similarity=evaluator_result.similarity,
            missing_concepts=list(evaluator_result.missing_concepts),
            misconception_detected=evaluator_result.misconception_detected,
        )
