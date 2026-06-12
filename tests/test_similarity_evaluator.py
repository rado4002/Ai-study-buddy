from services.answer_evaluation import (
    AnswerEvaluationInput,
    AnswerEvaluator,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
    SimilarityAnswerEvaluator,
)


def _input(student_answer: str) -> AnswerEvaluationInput:
    return AnswerEvaluationInput(
        question="What does a stack follow?",
        reference_answer="A stack follows LIFO",
        student_answer=student_answer,
    )


def test_evaluator_returns_evaluation_result():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("A stack follows LIFO"))

    assert isinstance(result, EvaluationResult)


def test_identical_answer_returns_correct():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("A stack follows LIFO"))

    assert result.label == EvaluationLabel.CORRECT
    assert result.score == 1.0
    assert result.similarity == 1.0
    assert result.diagnosis == "The student answer is close to the reference answer."
    assert result.feedback == "Good answer. Your response matches the main idea."


def test_unrelated_answer_is_not_correct():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("Photosynthesis happens in plants"))

    assert result.label != EvaluationLabel.CORRECT


def test_evaluator_type_is_baseline_similarity():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("A stack follows LIFO"))

    assert result.evaluator_type == EvaluatorType.BASELINE_SIMILARITY


def test_similarity_is_between_zero_and_one():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("Photosynthesis happens in plants"))

    assert result.similarity is not None
    assert 0.0 <= result.similarity <= 1.0
    assert 0.0 <= result.score <= 1.0


def test_evaluator_implements_answer_evaluator():
    evaluator = SimilarityAnswerEvaluator()

    assert isinstance(evaluator, AnswerEvaluator)


def test_threshold_outputs_for_unrelated_answer():
    evaluator = SimilarityAnswerEvaluator()

    result = evaluator.evaluate(_input("Photosynthesis happens in plants"))

    assert result.label == EvaluationLabel.OFF_TOPIC
    assert result.diagnosis == "The answer appears unrelated to the reference answer."
    assert result.feedback == (
        "Your answer seems off-topic. Re-read the question and answer based on the expected concept."
    )
