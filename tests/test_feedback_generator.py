import sys

from services.answer_evaluation import EvaluationLabel, FeedbackGenerator, generate_feedback


def test_correct_feedback():
    feedback = generate_feedback(EvaluationLabel.CORRECT, score=1.0)

    assert feedback == "Good answer. You understood the main idea."


def test_partially_correct_feedback():
    feedback = generate_feedback(EvaluationLabel.PARTIALLY_CORRECT, score=0.7)

    assert feedback == "Your answer is on the right track, but it may be incomplete."


def test_missing_key_concept_with_concept_names():
    feedback = generate_feedback(
        EvaluationLabel.MISSING_KEY_CONCEPT,
        score=0.45,
        missing_concepts=["LIFO order", "push and pop"],
    )

    assert feedback == "Your answer misses an important key concept: LIFO order, and push and pop."


def test_missing_key_concept_without_concept_names():
    feedback = generate_feedback(EvaluationLabel.MISSING_KEY_CONCEPT, score=0.45)

    assert feedback == "Your answer misses an important key concept."


def test_misconception_feedback():
    feedback = generate_feedback(EvaluationLabel.MISCONCEPTION, score=0.25)

    assert "shows a misunderstanding" in feedback
    assert "expected idea" in feedback


def test_misconception_flag_overrides_label_feedback():
    feedback = generate_feedback(
        EvaluationLabel.PARTIALLY_CORRECT,
        score=0.65,
        misconception_detected=True,
    )

    assert "shows a misunderstanding" in feedback


def test_incorrect_feedback():
    feedback = generate_feedback(EvaluationLabel.INCORRECT, score=0.4)

    assert feedback == (
        "Your answer does not match the expected idea well. Review the concept and try again."
    )


def test_off_topic_feedback():
    feedback = generate_feedback(EvaluationLabel.OFF_TOPIC, score=0.1)

    assert feedback == "Your answer seems off-topic. Re-read the question and answer the expected concept."


def test_beginner_secondary_wording():
    generator = FeedbackGenerator()

    feedback = generator.generate_feedback(
        EvaluationLabel.PARTIALLY_CORRECT,
        score=0.7,
        learning_level="secondary school",
    )

    assert feedback == "You are close, but one part may be missing."


def test_university_advanced_wording():
    generator = FeedbackGenerator()

    feedback = generator.generate_feedback(
        EvaluationLabel.INCORRECT,
        score=0.4,
        learning_level="university cs",
    )

    assert feedback == (
        "Your answer does not align with the expected concept. "
        "Review the underlying idea and retry with more precise reasoning."
    )


def test_feedback_generator_does_not_load_external_models():
    generate_feedback(EvaluationLabel.CORRECT, score=1.0)

    assert "sentence_transformers" not in sys.modules
