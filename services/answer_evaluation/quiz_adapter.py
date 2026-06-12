"""Adapter between generated quiz questions and answer evaluation."""

from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any

from services.answer_evaluation.answer_evaluation_service import AnswerEvaluationService
from services.answer_evaluation.hybrid_evaluator import HybridAnswerEvaluator
from services.answer_evaluation.models import AnswerEvaluationInput, EvaluationResult


class QuizAnswerEvaluationAdapterError(ValueError):
    """Raised when a quiz answer cannot be evaluated through the adapter."""


def _required_text(value: Any, field_name: str) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        raise QuizAnswerEvaluationAdapterError(f"{field_name} is required for answer evaluation.")
    return text


def _enum_value(value: Any) -> Any:
    return value.value if isinstance(value, Enum) else value


def build_answer_evaluation_input_from_quiz(
    question: dict,
    student_answer: str,
    student_profile: str | None = None,
    subject: str | None = None,
) -> AnswerEvaluationInput:
    """Build answer-evaluation input from the existing quiz question shape."""
    question_text = _required_text(question.get("question", ""), "question")
    reference_answer = _required_text(
        question.get("expected_answer") or question.get("answer"),
        "reference_answer",
    )
    cleaned_student_answer = _required_text(student_answer, "student_answer")

    return AnswerEvaluationInput(
        question=question_text,
        reference_answer=reference_answer,
        student_answer=cleaned_student_answer,
        subject=subject,
        topic=question.get("topic") or question.get("skill_tested"),
        difficulty=question.get("difficulty"),
        learning_level=student_profile,
    )


def map_evaluation_label_to_quiz_status(label: Any) -> str:
    """Map answer-evaluation labels to existing quiz correction statuses."""
    label_value = str(_enum_value(label) or "").upper()
    return {
        "CORRECT": "correct",
        "PARTIALLY_CORRECT": "partial",
        "MISSING_KEY_CONCEPT": "partial",
        "MISCONCEPTION": "incorrect",
        "INCORRECT": "incorrect",
        "OFF_TOPIC": "incorrect",
    }.get(label_value, "incorrect")


def _raw_evaluation_payload(evaluation: EvaluationResult) -> dict[str, Any]:
    raw = asdict(evaluation) if is_dataclass(evaluation) else dict(vars(evaluation))
    return {key: _enum_value(value) for key, value in raw.items()}


def _diagnostic_notes(evaluation: EvaluationResult) -> str:
    raw_label = _enum_value(evaluation.label)
    notes = [f"Evaluator label: {raw_label}"]
    notes.append(f"Confidence: {_enum_value(evaluation.confidence)}")
    if evaluation.similarity is not None:
        notes.append(f"Similarity: {evaluation.similarity:.4f}")
    notes.append(f"Evaluator type: {_enum_value(evaluation.evaluator_type)}")
    if map_evaluation_label_to_quiz_status(evaluation.label) == "incorrect" and str(raw_label).upper() not in {
        "MISCONCEPTION",
        "INCORRECT",
        "OFF_TOPIC",
    }:
        notes.append("Unknown evaluator label mapped to incorrect.")
    return "; ".join(notes)


def _missing_or_confused_text(evaluation: EvaluationResult) -> str:
    missing_concepts = [concept.strip() for concept in evaluation.missing_concepts if concept.strip()]
    if missing_concepts:
        return "Missing key concepts: " + ", ".join(missing_concepts)
    if evaluation.label and str(_enum_value(evaluation.label)).upper() == "MISCONCEPTION":
        return evaluation.diagnosis or evaluation.feedback
    return ""


def map_evaluation_result_to_correction_payload(
    evaluation: EvaluationResult,
    question: dict,
) -> dict[str, Any]:
    """Map an evaluation result to the correction dictionary consumed by the app."""
    status = map_evaluation_label_to_quiz_status(evaluation.label)
    expected_answer = question.get("expected_answer") or question.get("answer") or ""
    topic = question.get("topic") or question.get("skill_tested") or "Quiz answer"
    feedback = evaluation.feedback or ""
    explanation = evaluation.diagnosis or feedback

    return {
        "status": status,
        "is_correct": status == "correct",
        "feedback": feedback,
        "what_went_well": feedback if status == "correct" else "",
        "what_is_missing_or_confused": _missing_or_confused_text(evaluation),
        "expected_answer": expected_answer,
        "correct_answer": expected_answer,
        "explanation": explanation,
        "recommended_next_step": feedback,
        "diagnostic_notes": _diagnostic_notes(evaluation),
        "topic": topic,
        "raw_evaluation": _raw_evaluation_payload(evaluation),
    }


def evaluate_quiz_answer(
    question: dict,
    student_answer: str,
    student_profile: str | None = None,
    subject: str | None = None,
    service: AnswerEvaluationService | None = None,
) -> dict[str, Any]:
    """Evaluate a quiz answer and return the existing correction payload shape."""
    input_data = build_answer_evaluation_input_from_quiz(
        question=question,
        student_answer=student_answer,
        student_profile=student_profile,
        subject=subject,
    )
    evaluation_service = service or AnswerEvaluationService(evaluator=HybridAnswerEvaluator())
    evaluation = evaluation_service.evaluate_answer(input_data)
    return map_evaluation_result_to_correction_payload(evaluation, question)
