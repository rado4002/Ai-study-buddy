import pytest

from services.answer_evaluation import (
    AnswerEvaluationInput,
    AnswerEvaluator,
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)


def test_valid_answer_evaluation_input_creation():
    input_data = AnswerEvaluationInput(
        question="What is a stack?",
        reference_answer="A stack is a last-in, first-out data structure.",
        student_answer="It removes the last item added first.",
        subject="Computer Science",
        topic="Stacks",
        difficulty="easy",
        learning_level="university CS",
    )

    assert input_data.question == "What is a stack?"
    assert input_data.topic == "Stacks"


def test_valid_evaluation_result_creation():
    result = EvaluationResult(
        label=EvaluationLabel.PARTIALLY_CORRECT,
        score=0.5,
        confidence=ConfidenceLevel.MEDIUM,
        diagnosis="The core idea is present, but the definition is incomplete.",
        feedback="Mention last-in, first-out explicitly.",
        evaluator_type=EvaluatorType.PLACEHOLDER,
        similarity=0.72,
        missing_concepts=["last-in, first-out"],
    )

    assert result.label == EvaluationLabel.PARTIALLY_CORRECT
    assert result.similarity == 0.72
    assert result.misconception_detected is False


@pytest.mark.parametrize(
    ("field_name", "kwargs"),
    [
        ("question", {"question": "   "}),
        ("reference_answer", {"reference_answer": ""}),
        ("student_answer", {"student_answer": "\n"}),
    ],
)
def test_empty_required_input_fields_are_rejected(field_name, kwargs):
    values = {
        "question": "What is a variable?",
        "reference_answer": "A named value.",
        "student_answer": "A value with a name.",
    }
    values.update(kwargs)

    with pytest.raises(ValueError, match=f"{field_name} must not be empty"):
        AnswerEvaluationInput(**values)


@pytest.mark.parametrize("score", [-0.1, 1.1])
def test_invalid_score_is_rejected(score):
    with pytest.raises(ValueError, match="score must be between 0.0 and 1.0"):
        EvaluationResult(
            label=EvaluationLabel.INCORRECT,
            score=score,
            confidence=ConfidenceLevel.LOW,
            diagnosis="Invalid score.",
            feedback="Invalid score.",
            evaluator_type=EvaluatorType.PLACEHOLDER,
        )


@pytest.mark.parametrize("similarity", [-0.01, 1.01])
def test_invalid_similarity_is_rejected(similarity):
    with pytest.raises(ValueError, match="similarity must be between 0.0 and 1.0"):
        EvaluationResult(
            label=EvaluationLabel.CORRECT,
            score=1.0,
            confidence=ConfidenceLevel.HIGH,
            diagnosis="Similarity is out of range.",
            feedback="Similarity is out of range.",
            evaluator_type=EvaluatorType.PLACEHOLDER,
            similarity=similarity,
        )


def test_missing_concepts_defaults_to_empty_list():
    result = EvaluationResult(
        label=EvaluationLabel.CORRECT,
        score=1.0,
        confidence=ConfidenceLevel.HIGH,
        diagnosis="Correct.",
        feedback="Good answer.",
        evaluator_type=EvaluatorType.PLACEHOLDER,
    )

    assert result.missing_concepts == []
    assert result.misconception_detected is False


def test_dummy_evaluator_can_implement_answer_evaluator():
    class DummyEvaluator(AnswerEvaluator):
        def evaluate(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
            return EvaluationResult(
                label=EvaluationLabel.CORRECT,
                score=1.0,
                confidence=ConfidenceLevel.HIGH,
                diagnosis=f"Answered: {input_data.question}",
                feedback="Correct.",
                evaluator_type=EvaluatorType.PLACEHOLDER,
            )

    evaluator = DummyEvaluator()
    input_data = AnswerEvaluationInput(
        question="What is a queue?",
        reference_answer="A queue is first-in, first-out.",
        student_answer="The first item added is removed first.",
    )

    result = evaluator.evaluate(input_data)

    assert result.label == EvaluationLabel.CORRECT
    assert result.evaluator_type == EvaluatorType.PLACEHOLDER
