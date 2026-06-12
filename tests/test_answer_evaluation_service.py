import sys
from dataclasses import asdict

from services.answer_evaluation import (
    AnswerEvaluationInput,
    AnswerEvaluationService,
    AnswerEvaluator,
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)


def _input(student_answer: str = "A stack follows LIFO") -> AnswerEvaluationInput:
    return AnswerEvaluationInput(
        question="What does a stack follow?",
        reference_answer="A stack follows LIFO",
        student_answer=student_answer,
        learning_level="secondary school",
    )


class DummyEvaluator(AnswerEvaluator):
    def evaluate(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
        return EvaluationResult(
            label=EvaluationLabel.MISSING_KEY_CONCEPT,
            score=0.42,
            confidence=ConfidenceLevel.MEDIUM,
            diagnosis="The answer omits the central ordering rule.",
            feedback="Evaluator feedback should be replaced.",
            evaluator_type=EvaluatorType.PLACEHOLDER,
            similarity=0.42,
            missing_concepts=["LIFO order"],
            misconception_detected=False,
        )


class RecordingFeedbackGenerator:
    def __init__(self) -> None:
        self.calls = []

    def generate_feedback(
        self,
        label,
        score,
        missing_concepts=None,
        misconception_detected=False,
        learning_level=None,
    ) -> str:
        self.calls.append(
            {
                "label": label,
                "score": score,
                "missing_concepts": missing_concepts,
                "misconception_detected": misconception_detected,
                "learning_level": learning_level,
            }
        )
        return "Generated service feedback."


def test_service_returns_evaluation_result():
    service = AnswerEvaluationService()

    result = service.evaluate_answer(_input())

    assert isinstance(result, EvaluationResult)


def test_default_service_uses_similarity_evaluator():
    service = AnswerEvaluationService()

    result = service.evaluate_answer(_input())

    assert result.label == EvaluationLabel.CORRECT
    assert result.evaluator_type == EvaluatorType.BASELINE_SIMILARITY
    assert result.similarity == 1.0


def test_custom_dummy_evaluator_can_be_injected():
    service = AnswerEvaluationService(evaluator=DummyEvaluator())

    result = service.evaluate_answer(_input("It removes the first item first."))

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT
    assert result.score == 0.42
    assert result.evaluator_type == EvaluatorType.PLACEHOLDER


def test_feedback_generator_is_used_and_replaces_evaluator_feedback():
    feedback_generator = RecordingFeedbackGenerator()
    service = AnswerEvaluationService(
        evaluator=DummyEvaluator(),
        feedback_generator=feedback_generator,
    )

    result = service.evaluate_answer(_input("It removes the first item first."))

    assert result.feedback == "Generated service feedback."
    assert feedback_generator.calls == [
        {
            "label": EvaluationLabel.MISSING_KEY_CONCEPT,
            "score": 0.42,
            "missing_concepts": ["LIFO order"],
            "misconception_detected": False,
            "learning_level": "secondary school",
        }
    ]


def test_evaluator_fields_are_preserved():
    service = AnswerEvaluationService(evaluator=DummyEvaluator())

    result = service.evaluate_answer(_input("It removes the first item first."))

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT
    assert result.score == 0.42
    assert result.confidence == ConfidenceLevel.MEDIUM
    assert result.similarity == 0.42
    assert result.diagnosis == "The answer omits the central ordering rule."
    assert result.missing_concepts == ["LIFO order"]
    assert result.misconception_detected is False
    assert result.evaluator_type == EvaluatorType.PLACEHOLDER


def test_input_data_is_not_mutated():
    input_data = _input("It removes the first item first.")
    before = asdict(input_data)
    service = AnswerEvaluationService(evaluator=DummyEvaluator())

    service.evaluate_answer(input_data)

    assert asdict(input_data) == before


def test_service_has_no_ui_rag_or_llm_dependency():
    service = AnswerEvaluationService(evaluator=DummyEvaluator())

    service.evaluate_answer(_input("It removes the first item first."))

    assert "streamlit" not in sys.modules
    assert "services.rag" not in sys.modules
    assert "services.llm" not in sys.modules
