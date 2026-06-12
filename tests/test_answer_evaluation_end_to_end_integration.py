import json
import sqlite3
import sys
from uuid import uuid4
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.modules.setdefault("streamlit", SimpleNamespace(session_state={}))
import app  # noqa: E402
from database import initialize_database  # noqa: E402
from models import Document, StudentProfile, Subject  # noqa: E402
from repositories.document_repository import create_document  # noqa: E402
from repositories.profile_repository import create_profile  # noqa: E402
from repositories.quiz_repository import (  # noqa: E402
    list_quiz_results,
    list_weak_topics,
    save_quiz_result,
    update_weak_topic_from_incorrect_answer,
)
from repositories.subject_repository import create_subject  # noqa: E402
from services.answer_evaluation.models import (  # noqa: E402
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from services.answer_evaluation.quiz_adapter import (  # noqa: E402
    QuizAnswerEvaluationAdapterError,
    evaluate_quiz_answer,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROTECTED_HASHES = {
    "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv": "f5e82402fb993f741a5dce1be4a7ccfb8bc9d9ab8ffacdc066d374a4d106bf57",
    "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv": "8a6ab76a2c5fd29c4de5f59211d298579bf4de7346549d8b7cb11289234ea673",
    "training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json": "99382867de0a3943f712b1cb2f258e399c06fca40480bafbe289da4f0c5a8f95",
    "services/answer_evaluation/concept_coverage.py": "5cf7bb82b49c34d00b6872e22d646d3e7dfd4b9e993c218a75805acf3f3853f8",
    "services/answer_evaluation/hybrid_evaluator.py": "76bbd7004fa470d6a35f9a623c6864bb2518b1227728b6071a6b7d5d7ff480c0",
    "prompts.py": "da9b282872749e7b0b6f82b59130373bf3c840c8f156dd1db304ed276171e3c6",
    "services/rag.py": "c0d86b1c8d157c11adf4d351e54ae55734589fb10f9d8b958e769f1c6f0b8f03",
    "services/llm.py": "ea1e5a5f779408186457814052f411ae497697a46c8163828931abd183dfb0f5",
    "database.py": "68dc3e7f1042cf7ccdf9a0bd40ac89880d9676b5227849b65655c0c0ae8484f0",
    "services/quiz.py": "2dd68de6ca72afc37b4ef4a95bc58fb680d61304e3d55a2d81926a5dc12cd169",
}


def _question(**overrides):
    question = {
        "question": "Why does binary search need sorted input?",
        "expected_answer": "Sorted input lets each comparison discard one half safely.",
        "answer": "Sorted input lets each comparison discard one half safely.",
        "topic": "Binary Search",
        "skill_tested": "reasoning",
        "difficulty": "medium",
        "question_type": "Explanation",
        "source_relevance": "Uses the sorted-array assumption from the document.",
    }
    question.update(overrides)
    return question


def _evaluation(label=EvaluationLabel.MISSING_KEY_CONCEPT, **overrides):
    values = {
        "label": label,
        "score": 0.5,
        "confidence": ConfidenceLevel.MEDIUM,
        "diagnosis": "The answer misses why sorted order makes elimination safe.",
        "feedback": "Mention sorted order and safe half removal.",
        "evaluator_type": EvaluatorType.HYBRID,
        "similarity": 0.58,
        "missing_concepts": ["safe half removal"],
        "misconception_detected": False,
    }
    values.update(overrides)
    return EvaluationResult(**values)


class DummyEvaluationService:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def evaluate_answer(self, input_data):
        self.calls.append(input_data)
        return self.result


class _Context:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeStreamlit:
    def __init__(self, answer):
        self.session_state = {"language": "en", "quiz_answer_21:1": answer}
        self.markdowns = []
        self.warnings = []
        self.successes = []
        self.errors = []

    def expander(self, label):
        return _Context()

    def spinner(self, label):
        return _Context()

    def markdown(self, value):
        self.markdowns.append(value)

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

    def write(self, value):
        pass


def _workspace_db_path() -> Path:
    db_dir = PROJECT_ROOT / ".pytest_tmp" / "step38_validation"
    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / f"{uuid4().hex}.db"


def _seed_database(db_path: Path):
    initialize_database(db_path)
    with sqlite3.connect(db_path) as conn:
        profile_id = create_profile(conn, StudentProfile(id=None, name="University CS"))
        subject_id = create_subject(conn, Subject(id=None, name="Computer Science"))
    document_id = create_document(
        Document(
            id=None,
            subject_id=subject_id,
            file_name="binary.txt",
            file_type="txt",
            storage_path="data/uploads/binary.txt",
            retrieval_ready=True,
        ),
        db_path=db_path,
    )
    return SimpleNamespace(id=profile_id, name="University CS"), document_id


def _patch_app_persistence(monkeypatch, db_path: Path):
    monkeypatch.setattr(app, "save_quiz_result", lambda result: save_quiz_result(result, db_path=db_path))
    monkeypatch.setattr(
        app,
        "update_weak_topic_from_incorrect_answer",
        lambda result: update_weak_topic_from_incorrect_answer(result, db_path=db_path),
    )


def test_adapter_success_payload_can_be_saved_through_existing_quiz_persistence_path(monkeypatch):
    db_path = _workspace_db_path()
    profile, document_id = _seed_database(db_path)
    _patch_app_persistence(monkeypatch, db_path)
    correction = evaluate_quiz_answer(
        _question(),
        "It must be sorted so each comparison can safely remove half.",
        student_profile=profile.name,
        service=DummyEvaluationService(_evaluation()),
    )

    app.save_answer_correction(
        profile,
        {"document_id": document_id},
        _question(),
        "It must be sorted so each comparison can safely remove half.",
        correction,
    )

    saved = list_quiz_results(document_id=document_id, profile_id=profile.id, db_path=db_path)
    assert len(saved) == 1
    assert saved[0].score == 0.5
    assert saved[0].topic == "Binary Search"
    feedback = json.loads(saved[0].feedback)
    assert feedback["status"] == "partial"
    assert "Evaluator label: MISSING_KEY_CONCEPT" in feedback["diagnostic_notes"]


def test_adapter_success_payload_contains_all_fields_required_by_render_correction_feedback(monkeypatch):
    fake_st = FakeStreamlit("safe half removal")
    correction = evaluate_quiz_answer(
        _question(),
        "It uses sorted order for safe half removal.",
        service=DummyEvaluationService(_evaluation(label=EvaluationLabel.CORRECT, score=1.0, missing_concepts=[])),
    )

    monkeypatch.setattr(app, "st", fake_st)
    app.render_correction_feedback(correction)

    required = {
        "status",
        "what_went_well",
        "what_is_missing_or_confused",
        "expected_answer",
        "explanation",
        "recommended_next_step",
        "diagnostic_notes",
    }
    assert required.issubset(correction)
    assert any("Status" in item for item in fake_st.successes)
    assert any("Expected answer" in item for item in fake_st.markdowns)
    assert any("Diagnostic notes" in item for item in fake_st.markdowns)


def test_adapter_exception_falls_back_to_correct_answer(monkeypatch):
    fake_st = FakeStreamlit("I am not sure")
    fallback_payload = {
        "status": "partial",
        "is_correct": False,
        "expected_answer": "Sorted input.",
        "explanation": "Fallback explanation.",
    }
    calls = {"fallback": 0, "saved": 0}

    def failing_adapter(**kwargs):
        raise QuizAnswerEvaluationAdapterError("reference_answer is required for answer evaluation.")

    def fallback(**kwargs):
        calls["fallback"] += 1
        return fallback_payload

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "evaluate_quiz_answer", failing_adapter)
    monkeypatch.setattr(app, "correct_answer", fallback)
    monkeypatch.setattr(app, "save_answer_correction", lambda *args: calls.__setitem__("saved", calls["saved"] + 1))
    monkeypatch.setattr(app, "render_correction_feedback", lambda correction: None)

    app.render_quiz_output(
        {"questions": [_question()], "profile": "University CS", "sources": [{"text": "Sorted arrays."}]},
        SimpleNamespace(id=3, name="University CS"),
        {"document_id": 21, "chunks": [{"text": "Sorted arrays."}]},
    )

    assert calls == {"fallback": 1, "saved": 1}
    assert fake_st.session_state["quiz_corrections"]["21:1"] == fallback_payload
    assert fake_st.errors == []


def test_empty_student_answer_does_not_call_adapter_correct_answer_or_save(monkeypatch):
    fake_st = FakeStreamlit("   ")

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "evaluate_quiz_answer", lambda **kwargs: pytest.fail("adapter should not run"))
    monkeypatch.setattr(app, "correct_answer", lambda **kwargs: pytest.fail("fallback should not run"))
    monkeypatch.setattr(app, "save_answer_correction", lambda *args: pytest.fail("empty answer should not save"))

    app.render_quiz_output(
        {"questions": [_question()], "profile": "University CS"},
        SimpleNamespace(id=3, name="University CS"),
        {"document_id": 21, "chunks": []},
    )

    assert fake_st.warnings == [app.UI_TEXT["en"]["empty_quiz_answer"]]
    assert "21:1" not in fake_st.session_state["quiz_corrections"]


def test_missing_expected_answer_and_answer_triggers_controlled_fallback(monkeypatch):
    fake_st = FakeStreamlit("It needs ordering.")
    fallback_payload = {"status": "incorrect", "is_correct": False, "expected_answer": ""}
    calls = {"fallback": 0}

    def fallback(**kwargs):
        calls["fallback"] += 1
        assert kwargs["expected_answer"] == ""
        return fallback_payload

    monkeypatch.setattr(app, "st", fake_st)
    monkeypatch.setattr(app, "correct_answer", fallback)
    monkeypatch.setattr(app, "save_answer_correction", lambda *args: None)
    monkeypatch.setattr(app, "render_correction_feedback", lambda correction: None)

    app.render_quiz_output(
        {"questions": [_question(expected_answer="", answer="")], "profile": "University CS"},
        SimpleNamespace(id=3, name="University CS"),
        {"document_id": 21, "chunks": [{"text": "Binary search requires sorted input."}]},
    )

    assert calls["fallback"] == 1
    assert fake_st.session_state["quiz_corrections"]["21:1"] == fallback_payload
    assert fake_st.errors == []


def test_status_to_score_mapping_remains_unchanged():
    assert app.QUIZ_STATUS_SCORES == {
        "correct": 1.0,
        "partial": 0.5,
        "incorrect": 0.0,
    }


@pytest.mark.parametrize(("status", "expected_score"), [("partial", 0.5), ("incorrect", 0.0)])
def test_incorrect_or_partial_result_can_update_weak_topic_tracking(
    monkeypatch,
    status,
    expected_score,
):
    db_path = _workspace_db_path()
    profile, document_id = _seed_database(db_path)
    _patch_app_persistence(monkeypatch, db_path)
    correction = {
        "status": status,
        "is_correct": False,
        "expected_answer": "Sorted input.",
        "topic": "Binary Search",
        "diagnostic_notes": "Validation note.",
    }

    app.save_answer_correction(
        profile,
        {"document_id": document_id},
        _question(),
        "Learner answer",
        correction,
    )

    saved = list_quiz_results(document_id=document_id, profile_id=profile.id, db_path=db_path)
    weak_topics = list_weak_topics(document_id=document_id, profile_id=profile.id, db_path=db_path)
    assert saved[0].score == expected_score
    assert weak_topics[0].topic == "Binary Search"
    assert weak_topics[0].mistake_count == 1


def test_database_schema_is_unchanged():
    db_path = _workspace_db_path()
    initialize_database(db_path)
    with sqlite3.connect(db_path) as conn:
        quiz_columns = [row[1] for row in conn.execute("PRAGMA table_info(quiz_results)").fetchall()]
        weak_topic_columns = [row[1] for row in conn.execute("PRAGMA table_info(weak_topics)").fetchall()]

    assert quiz_columns == [
        "id",
        "document_id",
        "profile_id",
        "question",
        "expected_answer",
        "student_answer",
        "score",
        "topic",
        "feedback",
        "created_at",
    ]
    assert weak_topic_columns == [
        "id",
        "document_id",
        "profile_id",
        "topic",
        "mistake_count",
        "last_seen_at",
    ]


def test_protected_files_are_unchanged_for_step38():
    for relative_path, expected_hash in PROTECTED_HASHES.items():
        digest = sha256((PROJECT_ROOT / relative_path).read_bytes()).hexdigest()
        assert digest == expected_hash, relative_path


def test_importing_app_does_not_eagerly_load_semantic_model():
    assert "sentence_transformers" not in sys.modules
