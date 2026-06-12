from types import SimpleNamespace
import sys

import pytest

sys.modules.setdefault("streamlit", SimpleNamespace(session_state={}))
import app  # noqa: E402
from services.answer_evaluation.models import ConfidenceLevel, EvaluationLabel, EvaluationResult, EvaluatorType
from services.answer_evaluation.quiz_adapter import (
    QuizAnswerEvaluationAdapterError,
    build_answer_evaluation_input_from_quiz,
    evaluate_quiz_answer,
    map_evaluation_label_to_quiz_status,
    map_evaluation_result_to_correction_payload,
)


def _question(**overrides):
    question = {
        "question": "Why does binary search need sorted input?",
        "expected_answer": "Sorted input lets each comparison discard one half safely.",
        "answer": "Fallback answer.",
        "topic": "Binary Search",
        "skill_tested": "reasoning",
        "difficulty": "medium",
    }
    question.update(overrides)
    return question


def _evaluation(**overrides):
    values = {
        "label": EvaluationLabel.MISSING_KEY_CONCEPT,
        "score": 0.52,
        "confidence": ConfidenceLevel.MEDIUM,
        "diagnosis": "The answer does not explain safe elimination.",
        "feedback": "Mention sorted order and safe half removal.",
        "evaluator_type": EvaluatorType.HYBRID,
        "similarity": 0.61,
        "missing_concepts": ["safe elimination", "sorted order"],
        "misconception_detected": False,
    }
    values.update(overrides)
    return EvaluationResult(**values)


def test_build_input_from_full_quiz_question():
    input_data = build_answer_evaluation_input_from_quiz(
        _question(),
        "  It can remove half because the values are ordered.  ",
        student_profile="university CS",
        subject="Computer Science",
    )

    assert input_data.question == "Why does binary search need sorted input?"
    assert input_data.reference_answer == "Sorted input lets each comparison discard one half safely."
    assert input_data.student_answer == "It can remove half because the values are ordered."
    assert input_data.topic == "Binary Search"
    assert input_data.difficulty == "medium"
    assert input_data.learning_level == "university CS"
    assert input_data.subject == "Computer Science"


def test_build_input_uses_answer_when_expected_answer_is_missing():
    input_data = build_answer_evaluation_input_from_quiz(
        _question(expected_answer=""),
        "It must be sorted.",
    )

    assert input_data.reference_answer == "Fallback answer."


@pytest.mark.parametrize(
    ("question", "answer", "message"),
    [
        (_question(question=" "), "student answer", "question is required"),
        (_question(expected_answer="", answer=""), "student answer", "reference_answer is required"),
        (_question(), " ", "student_answer is required"),
    ],
)
def test_missing_required_input_raises_controlled_exception(question, answer, message):
    with pytest.raises(QuizAnswerEvaluationAdapterError, match=message):
        build_answer_evaluation_input_from_quiz(question, answer)


@pytest.mark.parametrize(
    ("label", "status"),
    [
        (EvaluationLabel.CORRECT, "correct"),
        (EvaluationLabel.PARTIALLY_CORRECT, "partial"),
        (EvaluationLabel.MISSING_KEY_CONCEPT, "partial"),
        (EvaluationLabel.MISCONCEPTION, "incorrect"),
        (EvaluationLabel.INCORRECT, "incorrect"),
        (EvaluationLabel.OFF_TOPIC, "incorrect"),
    ],
)
def test_label_to_status_mapping_covers_known_labels(label, status):
    assert map_evaluation_label_to_quiz_status(label) == status


def test_unknown_label_maps_to_incorrect():
    assert map_evaluation_label_to_quiz_status("NOT_A_REAL_LABEL") == "incorrect"


def test_evaluation_result_maps_to_correction_payload_with_required_keys():
    payload = map_evaluation_result_to_correction_payload(_evaluation(), _question())

    assert {
        "status",
        "is_correct",
        "feedback",
        "what_went_well",
        "what_is_missing_or_confused",
        "expected_answer",
        "correct_answer",
        "explanation",
        "recommended_next_step",
        "diagnostic_notes",
        "topic",
        "raw_evaluation",
    }.issubset(payload)
    assert payload["status"] == "partial"
    assert payload["is_correct"] is False
    assert payload["expected_answer"] == "Sorted input lets each comparison discard one half safely."
    assert payload["correct_answer"] == payload["expected_answer"]
    assert payload["topic"] == "Binary Search"


def test_missing_concepts_appear_in_what_is_missing_or_confused():
    payload = map_evaluation_result_to_correction_payload(_evaluation(), _question())

    assert "safe elimination" in payload["what_is_missing_or_confused"]
    assert "sorted order" in payload["what_is_missing_or_confused"]


def test_diagnostic_notes_include_evaluator_label_confidence_and_similarity():
    payload = map_evaluation_result_to_correction_payload(_evaluation(), _question())

    assert "Evaluator label: MISSING_KEY_CONCEPT" in payload["diagnostic_notes"]
    assert "Confidence: MEDIUM" in payload["diagnostic_notes"]
    assert "Similarity: 0.6100" in payload["diagnostic_notes"]
    assert "Evaluator type: HYBRID" in payload["diagnostic_notes"]


def test_raw_evaluation_is_included():
    payload = map_evaluation_result_to_correction_payload(_evaluation(), _question())

    assert payload["raw_evaluation"]["label"] == "MISSING_KEY_CONCEPT"
    assert payload["raw_evaluation"]["confidence"] == "MEDIUM"
    assert payload["raw_evaluation"]["evaluator_type"] == "HYBRID"


def test_no_database_schema_change_is_required():
    payload = map_evaluation_result_to_correction_payload(_evaluation(), _question())
    feedback_text = app.correction_feedback_text(payload, _question())

    assert "raw_evaluation" in payload
    assert "CREATE TABLE" not in feedback_text


class DummyEvaluationService:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def evaluate_answer(self, input_data):
        self.calls.append(input_data)
        return self.result


def test_evaluate_quiz_answer_success_path_returns_correction_payload():
    service = DummyEvaluationService(_evaluation(label=EvaluationLabel.CORRECT, score=1.0))

    payload = evaluate_quiz_answer(
        _question(),
        "Sorted order makes half elimination safe.",
        student_profile="university CS",
        service=service,
    )

    assert payload["status"] == "correct"
    assert payload["is_correct"] is True
    assert service.calls[0].learning_level == "university CS"


class _Context:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeStreamlit:
    def __init__(self, answer):
        self.session_state = {"language": "en", "quiz_answer_11:1": answer}
        self.warnings = []
        self.successes = []
        self.errors = []

    def expander(self, label):
        return _Context()

    def spinner(self, label):
        return _Context()

    def markdown(self, value):
        pass

    def text_area(self, *args, **kwargs):
        pass

    def button(self, *args, **kwargs):
        return True

    def warning(self, value):
        self.warnings.append(value)

    def success(self, value):
        self.successes.append(value)

    def error(self, value):
        self.errors.append(value)


def test_app_answer_evaluation_success_path_uses_correction_payload(monkeypatch):
    fake_st = FakeStreamlit("sorted input")
    correction = {"status": "correct", "is_correct": True, "expected_answer": "Sorted input."}
    saved = {}

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "evaluate_quiz_answer", lambda **kwargs: correction)
    monkeypatch.setattr(app, "correct_answer", lambda **kwargs: pytest.fail("fallback should not run"))
    monkeypatch.setattr(app, "save_answer_correction", lambda *args: saved.setdefault("correction", args[4]))
    monkeypatch.setattr(app, "render_correction_feedback", lambda payload: None)

    app.render_quiz_output(
        {"questions": [_question(expected_answer="Sorted input.")], "profile": "university CS"},
        SimpleNamespace(id=1, name="University CS"),
        {"document_id": 11, "chunks": []},
    )

    assert fake_st.session_state["quiz_corrections"]["11:1"] == correction
    assert saved["correction"] == correction


def test_app_answer_evaluation_exception_falls_back_to_correct_answer(monkeypatch):
    fake_st = FakeStreamlit("not sure")
    fallback = {"status": "partial", "is_correct": False, "expected_answer": "Sorted input."}
    calls = {"fallback": 0}

    def failing_evaluator(**kwargs):
        raise QuizAnswerEvaluationAdapterError("missing reference")

    def fake_correct_answer(**kwargs):
        calls["fallback"] += 1
        return fallback

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "evaluate_quiz_answer", failing_evaluator)
    monkeypatch.setattr(app, "correct_answer", fake_correct_answer)
    monkeypatch.setattr(app, "save_answer_correction", lambda *args: None)
    monkeypatch.setattr(app, "render_correction_feedback", lambda payload: None)

    app.render_quiz_output(
        {"questions": [_question(expected_answer="Sorted input.")], "profile": "university CS"},
        SimpleNamespace(id=1, name="University CS"),
        {"document_id": 11, "chunks": []},
    )

    assert calls["fallback"] == 1
    assert fake_st.session_state["quiz_corrections"]["11:1"] == fallback


def test_app_empty_answer_does_not_call_evaluator_or_fallback(monkeypatch):
    fake_st = FakeStreamlit("   ")

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "evaluate_quiz_answer", lambda **kwargs: pytest.fail("evaluator should not run"))
    monkeypatch.setattr(app, "correct_answer", lambda **kwargs: pytest.fail("fallback should not run"))

    app.render_quiz_output(
        {"questions": [_question(expected_answer="Sorted input.")], "profile": "university CS"},
        SimpleNamespace(id=1, name="University CS"),
        {"document_id": 11, "chunks": []},
    )

    assert fake_st.warnings == [app.UI_TEXT["en"]["empty_quiz_answer"]]
