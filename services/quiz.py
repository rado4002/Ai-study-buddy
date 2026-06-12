"""Quiz generation, answer correction, and weak-topic review logic."""

import json
import re
from collections import defaultdict
from typing import Any

from config import TOP_K_CHUNKS
from prompts import INSUFFICIENT_CONTEXT_RESPONSE, build_correction_prompt, build_quiz_prompt
from models import QuizResult
from repositories.quiz_repository import (
    get_quiz_results_by_document_and_profile,
    persist_weak_topic_summaries,
)
from services.embeddings import embed_query
from services.llm import generate_response
from services.vector_store import search_chunks


class QuizError(ValueError):
    """Raised when quiz input is invalid."""


STATUS_SCORES = {
    "correct": 1.0,
    "partial": 0.5,
    "incorrect": 0.0,
}

DIFFICULTY_WEIGHTS = {
    "easy": 0.0,
    "low": 0.0,
    "medium": 0.5,
    "moderate": 0.5,
    "hard": 1.0,
    "difficult": 1.0,
    "high": 1.0,
}

QUESTION_TYPES = {
    "recall": "Recall",
    "explanation": "Explanation",
    "application": "Application",
    "comparison": "Comparison",
    "mistake detection": "Mistake Detection",
    "mistake_detection": "Mistake Detection",
    "transfer": "Transfer",
    "reflection": "Reflection",
}


def _context_from_input(context: str | list[dict[str, Any]]) -> str:
    if isinstance(context, str):
        cleaned = context.strip()
    else:
        cleaned = "\n\n".join(
            chunk.get("text", "").strip()
            for chunk in context
            if chunk.get("text", "").strip()
        )
    if not cleaned:
        raise QuizError("Quiz context cannot be empty.")
    return cleaned


def _context_text_or_empty(context: str | list[dict[str, Any]] | None) -> str:
    if context is None:
        return ""
    if isinstance(context, str):
        return context.strip()
    return "\n\n".join(
        chunk.get("text", "").strip()
        for chunk in context
        if isinstance(chunk, dict) and chunk.get("text", "").strip()
    )


def _source_refs_from_context(context: str | list[dict[str, Any]] | None) -> list[str]:
    if not isinstance(context, list):
        return []
    refs: list[str] = []
    for chunk in context:
        metadata = chunk.get("metadata", {}) if isinstance(chunk, dict) else {}
        if not isinstance(metadata, dict):
            continue
        label_parts = []
        if metadata.get("file_name"):
            label_parts.append(str(metadata["file_name"]))
        if metadata.get("page_number") is not None:
            label_parts.append(f"page {metadata['page_number']}")
        if metadata.get("chunk_index") is not None:
            label_parts.append(f"chunk {metadata['chunk_index']}")
        if label_parts:
            refs.append(", ".join(label_parts))
    return list(dict.fromkeys(refs))


def _feedback_payload(feedback: str) -> dict[str, Any]:
    try:
        data = json.loads(feedback)
    except (TypeError, json.JSONDecodeError):
        return {"feedback": feedback}
    return data if isinstance(data, dict) else {"feedback": feedback}


def _result_status(result: QuizResult, payload: dict[str, Any]) -> str:
    status = str(payload.get("status", "")).strip().lower()
    if status in STATUS_SCORES:
        return status
    if result.score >= 0.99:
        return "correct"
    if result.score > 0.0:
        return "partial"
    return "incorrect"


def _difficulty_weight(value: Any) -> float:
    normalized = str(value or "").strip().lower()
    if not normalized:
        return 0.0
    return DIFFICULTY_WEIGHTS.get(normalized, 0.5)


def _question_type(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    return QUESTION_TYPES.get(normalized, str(value or "").strip() or "Recall")


def _dedupe_nonempty(values: list[str], limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        cleaned = value.strip()
        if not cleaned or cleaned.lower() in seen:
            continue
        seen.add(cleaned.lower())
        result.append(cleaned)
        if limit is not None and len(result) >= limit:
            break
    return result


def _weakness_level(score: float, incorrect: int, total: int) -> str:
    if score >= 0.7 or (incorrect >= 2 and total >= 2):
        return "high"
    if score >= 0.35:
        return "medium"
    return "low"


def _recommended_focus(level: str, topic: str, confusions: list[str]) -> str:
    if confusions:
        target = confusions[0]
    else:
        target = f"the core idea of {topic}"
    if level == "high":
        return f"Relearn {topic} from the source, then fix this confusion: {target}"
    if level == "medium":
        return f"Review {topic} and practice explaining: {target}"
    return f"Do one quick check on {topic}: {target}"


def detect_weak_topics(results: list[QuizResult]) -> list[dict[str, Any]]:
    """Group saved quiz results by topic and compute deterministic weakness signals."""
    grouped: dict[str, list[tuple[QuizResult, dict[str, Any], str]]] = defaultdict(list)
    for result in results:
        payload = _feedback_payload(result.feedback)
        topic = (
            str(payload.get("topic") or result.topic or payload.get("skill_tested") or "")
            .strip()
        )
        if not topic:
            topic = "Untitled topic"
        grouped[topic].append((result, payload, _result_status(result, payload)))

    summaries: list[dict[str, Any]] = []
    for topic, entries in grouped.items():
        total = len(entries)
        correct = sum(1 for _, _, status in entries if status == "correct")
        partial = sum(1 for _, _, status in entries if status == "partial")
        incorrect = sum(1 for _, _, status in entries if status == "incorrect")
        score_values = [STATUS_SCORES[status] for _, _, status in entries]
        average_score = round(sum(score_values) / total, 2) if total else 0.0
        repeated_mistakes = partial + incorrect
        difficulty_signal = round(
            sum(_difficulty_weight(payload.get("difficulty")) for _, payload, _ in entries) / total,
            2,
        )
        error_rate = 1.0 - average_score
        repeated_penalty = min(max(repeated_mistakes - 1, 0) * 0.08, 0.24)
        difficulty_bonus = difficulty_signal * 0.12
        weakness_score = round(min(1.0, error_rate + repeated_penalty + difficulty_bonus), 2)
        weakness_level = _weakness_level(weakness_score, incorrect, total)
        confusion_values: list[str] = []
        for _, payload, status in entries:
            if status == "correct":
                continue
            confusion_values.extend(
                [
                    str(payload.get("what_is_missing_or_confused", "")),
                    str(payload.get("diagnostic_notes", "")),
                    str(payload.get("feedback", "")),
                ]
            )
        confusions = _dedupe_nonempty(confusion_values)

        source_values: list[str] = []
        for _, payload, _ in entries:
            source_values.extend(
                [
                    str(payload.get("source_reference", "")),
                    str(payload.get("source_relevance", "")),
                ]
            )
        source_refs = _dedupe_nonempty(source_values)
        question_types = _dedupe_nonempty(
            [_question_type(payload.get("question_type") or payload.get("type")) for _, payload, _ in entries]
        )
        skills = _dedupe_nonempty(
            [str(payload.get("skill_tested", "")).strip() for _, payload, _ in entries]
        )

        summaries.append(
            {
                "topic": topic,
                "total_questions": total,
                "correct": correct,
                "partial": partial,
                "incorrect": incorrect,
                "average_score": average_score,
                "repeated_mistakes": repeated_mistakes,
                "difficulty_signal": difficulty_signal,
                "weakness_score": weakness_score,
                "weakness_level": weakness_level,
                "main_confusions": confusions[:3],
                "source_refs": source_refs[:3],
                "recommended_focus": _recommended_focus(weakness_level, topic, confusions),
                "question_types": question_types,
                "skills_tested": skills,
            }
        )

    return sorted(
        summaries,
        key=lambda item: (item["weakness_score"], item["repeated_mistakes"], item["topic"]),
        reverse=True,
    )


def detect_weak_topics_from_saved_results(
    document_id: int,
    profile_id: int,
    persist: bool = True,
    **repository_kwargs: Any,
) -> list[dict[str, Any]]:
    """Load saved quiz results, compute weak topics, and optionally sync counts."""
    results = get_quiz_results_by_document_and_profile(
        document_id=document_id,
        profile_id=profile_id,
        **repository_kwargs,
    )
    summaries = detect_weak_topics(results)
    if persist and summaries:
        persist_weak_topic_summaries(
            summaries,
            document_id=document_id,
            profile_id=profile_id,
            **repository_kwargs,
        )
    return summaries


def _is_university_profile(student_profile: str) -> bool:
    return student_profile.strip().lower() in {
        "university cs",
        "university",
        "cs",
        "computer science",
    }


def _context_sentence(context_text: str, topic: str) -> str:
    if not context_text:
        return INSUFFICIENT_CONTEXT_RESPONSE
    sentences = re.split(r"(?<=[.!?])\s+", context_text.replace("\n", " "))
    topic_words = [word for word in re.findall(r"\w+", topic.lower()) if len(word) > 2]
    for sentence in sentences:
        lowered = sentence.lower()
        if any(word in lowered for word in topic_words):
            return sentence.strip()[:500]
    return context_text.strip()[:500]


def generate_focused_review_content(
    weak_topics: list[dict[str, Any]],
    student_profile: str,
    source_context: str | list[dict[str, Any]] | None,
    quiz_results: list[QuizResult] | None = None,
) -> list[dict[str, Any]]:
    """Create deterministic focused review content from weak-topic summaries."""
    if not weak_topics:
        return []

    context_text = _context_text_or_empty(source_context)
    context_refs = _source_refs_from_context(source_context)
    insufficient_context = not context_text
    university = _is_university_profile(student_profile)
    reviews: list[dict[str, Any]] = []

    for topic in weak_topics:
        topic_name = str(topic.get("topic", "Untitled topic")).strip() or "Untitled topic"
        level = str(topic.get("weakness_level", "low"))
        confusions = [
            str(value).strip()
            for value in topic.get("main_confusions", [])
            if str(value).strip()
        ]
        why = (
            f"{topic.get('repeated_mistakes', 0)} of {topic.get('total_questions', 0)} answers "
            f"needed correction; average score was {topic.get('average_score', 0.0)}."
        )
        source_reference = (
            topic.get("source_refs") or context_refs or ["Uploaded source context"]
        )[0]

        if insufficient_context:
            explanation = INSUFFICIENT_CONTEXT_RESPONSE
            key_points = []
            example = ""
            common_mistake = confusions[0] if confusions else "The saved answers show confusion, but no source context was provided."
            how_to_fix = "Return to the uploaded material for this topic before practicing."
            practice_task = "Find the relevant source paragraph, then write one sentence that answers the missed question."
        elif university:
            source_line = _context_sentence(context_text, topic_name)
            explanation = (
                f"Focus on the exact reasoning for {topic_name}. Use the source claim, state the "
                "assumption it depends on, and test it against an edge case."
            )
            key_points = [
                f"Define {topic_name} using the source wording.",
                "Identify the condition or assumption that made the earlier answer incomplete.",
                "Check whether the reasoning still holds for a boundary case or counterexample.",
            ]
            example = f"Source-grounded reminder: {source_line}"
            common_mistake = confusions[0] if confusions else "Giving a label without the supporting reason."
            how_to_fix = "Answer with claim -> source reason -> consequence -> edge case check."
            practice_task = f"Write a three-step explanation of {topic_name}, then add one edge case."
        else:
            source_line = _context_sentence(context_text, topic_name)
            explanation = (
                f"Review {topic_name} in small steps. Start with the main idea, then say it in your own words."
            )
            key_points = [
                f"What {topic_name} means.",
                "One important detail from the source.",
                "One simple way to check your answer.",
            ]
            example = f"From the source: {source_line}"
            common_mistake = confusions[0] if confusions else "Missing the important detail from the source."
            how_to_fix = "Read the source sentence again, underline the key words, then answer in one short sentence."
            practice_task = f"Explain {topic_name} to a younger student in two short sentences."

        reviews.append(
            {
                "topic_name": topic_name,
                "weakness_level": level,
                "why_it_is_weak": why,
                "explanation": explanation,
                "key_points": key_points,
                "example": example,
                "common_mistake": common_mistake,
                "how_to_fix": how_to_fix,
                "practice_task": practice_task,
                "source_reference": source_reference,
                "mini_quiz_seed_notes": topic.get("recommended_focus", ""),
                "quiz_result_count": len(quiz_results or []),
            }
        )
    return reviews


def _review_by_topic(review_content: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(review.get("topic_name", "")).strip().lower(): review
        for review in review_content
        if str(review.get("topic_name", "")).strip()
    }


def generate_weak_topic_mini_quiz(
    weak_topics: list[dict[str, Any]],
    review_content: list[dict[str, Any]],
    student_profile: str,
    source_context: str | list[dict[str, Any]] | None,
    max_questions_per_topic: int = 3,
) -> dict[str, Any]:
    """Generate deterministic mini-quiz questions targeted to weak-topic summaries."""
    if not weak_topics:
        return {"questions": [], "raw_response": "No weak topics found.", "sources": []}
    if max_questions_per_topic <= 0:
        raise QuizError("Max questions per topic must be greater than zero.")

    context_text = _context_text_or_empty(source_context)
    if not context_text:
        return {
            "questions": [],
            "raw_response": INSUFFICIENT_CONTEXT_RESPONSE,
            "sources": source_context if isinstance(source_context, list) else [],
        }

    university = _is_university_profile(student_profile)
    reviews = _review_by_topic(review_content)
    context_refs = _source_refs_from_context(source_context)
    questions: list[dict[str, str]] = []

    for topic in weak_topics:
        topic_name = str(topic.get("topic", "Untitled topic")).strip() or "Untitled topic"
        level = str(topic.get("weakness_level", "low"))
        review = reviews.get(topic_name.lower(), {})
        source_reference = str(
            review.get("source_reference")
            or (topic.get("source_refs") or context_refs or ["Uploaded source context"])[0]
        )
        confusion = (
            (topic.get("main_confusions") or [""])[0]
            or review.get("common_mistake")
            or f"the missed idea in {topic_name}"
        )
        question_count = min(max_questions_per_topic, 3)
        if level == "low":
            question_count = min(question_count, 1)
        elif level == "medium":
            question_count = min(question_count, 2)

        prompts = [
            (
                "Recall",
                f"What is the most important source detail about {topic_name}?",
                f"Name the source detail about {topic_name} and keep it grounded in the uploaded material.",
                "easy",
                "targeted_recall",
            ),
            (
                "Mistake Detection",
                f"What is wrong or missing in this weak answer about {topic_name}: {confusion}?",
                f"Identify the missing or confused part, then correct it using the source.",
                "medium",
                "fix_confusion",
            ),
            (
                "Transfer" if university else "Application",
                (
                    f"Apply {topic_name} to a nearby case and explain the reasoning step that prevents the same mistake."
                    if university
                    else f"Use {topic_name} in one simple example and explain it in your own words."
                ),
                (
                    "Use the source idea, state the reasoning, and mention one edge case or limitation."
                    if university
                    else "Use a concrete example and include the important source detail."
                ),
                "hard" if university else "medium",
                "focused_application",
            ),
        ]
        for question_type, question, expected, difficulty, skill in prompts[:question_count]:
            questions.append(
                {
                    "question": question,
                    "expected_answer": expected,
                    "answer": expected,
                    "topic": topic_name,
                    "difficulty": difficulty,
                    "question_type": question_type,
                    "skill_tested": skill,
                    "source_relevance": source_reference,
                }
            )

    return {
        "questions": questions,
        "raw_response": "Rule-based weak-topic mini-quiz generated from saved correction results.",
        "sources": source_context if isinstance(source_context, list) else [],
    }


def _clean_line(line: str) -> str:
    return line.strip().removeprefix("-").removeprefix("*").strip().replace("**", "").strip("*").strip()


def _line_value(line: str) -> str:
    cleaned = _clean_line(line)
    return cleaned.split(":", 1)[1].strip() if ":" in cleaned else ""


def _looks_like_question_heading(line: str) -> bool:
    return bool(re.fullmatch(r"question\s+\d+:?", line.strip().lower()))


def parse_quiz_response(raw_response: str) -> dict[str, Any]:
    """Parse simple quiz text into a stable dictionary."""
    questions: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    current_field: str | None = None

    for raw_line in raw_response.splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue
        lowered = line.lower()

        if lowered.startswith("question text"):
            if current is None:
                current = {
                    "question": "",
                    "question_type": "",
                    "expected_answer": "",
                    "answer": "",
                    "difficulty": "",
                    "skill_tested": "",
                    "source_relevance": "",
                    "topic": "",
                }
            current["question"] = _line_value(line)
            current_field = "question"
            continue
        if lowered.startswith("question"):
            if current:
                questions.append(current)
            question_value = _line_value(line)
            if _looks_like_question_heading(question_value):
                question_value = ""
            if not question_value and not _looks_like_question_heading(line):
                question_value = line
            current = {
                "question": question_value,
                "question_type": "",
                "expected_answer": "",
                "answer": "",
                "difficulty": "",
                "skill_tested": "",
                "source_relevance": "",
                "topic": "",
            }
            current_field = "question"
            continue
        if current is None:
            continue
        if lowered.startswith("type") or lowered.startswith("question type"):
            current["question_type"] = _line_value(line)
            current_field = "question_type"
            continue
        if lowered.startswith("expected answer") or lowered.startswith("answer"):
            value = _line_value(line)
            current["expected_answer"] = value
            current["answer"] = value
            current_field = "expected_answer"
            continue
        if lowered.startswith("difficulty"):
            current["difficulty"] = _line_value(line)
            current_field = "difficulty"
            continue
        if lowered.startswith("skill tested") or lowered.startswith("skill"):
            current["skill_tested"] = _line_value(line)
            current_field = "skill_tested"
            continue
        if lowered.startswith("source relevance"):
            current["source_relevance"] = _line_value(line)
            current_field = "source_relevance"
            continue
        if lowered.startswith("topic"):
            current["topic"] = _line_value(line)
            current_field = "topic"
            continue
        if current_field == "question" and not current["question"]:
            current["question"] = line
            continue
        if current_field:
            current[current_field] = f"{current[current_field]} {line}".strip()

    if current:
        questions.append(current)

    return {"questions": questions, "raw_response": raw_response}


def _parse_bool(value: str) -> bool | None:
    normalized = value.strip().lower()
    if normalized in {"yes", "true", "correct"}:
        return True
    if normalized in {"no", "false", "incorrect"}:
        return False
    return None


def _parse_status(value: str) -> str | None:
    normalized = value.strip().lower()
    if normalized in {"correct", "yes", "true"}:
        return "correct"
    if normalized in {"partial", "partially correct", "partly correct", "mostly correct"}:
        return "partial"
    if normalized in {"incorrect", "no", "false"}:
        return "incorrect"
    return None


def parse_correction_response(raw_response: str) -> dict[str, Any]:
    """Parse simple correction text into a stable dictionary."""
    result = {
        "status": "",
        "is_correct": None,
        "feedback": "",
        "what_went_well": "",
        "what_is_missing_or_confused": "",
        "expected_answer": "",
        "correct_answer": "",
        "explanation": "",
        "recommended_next_step": "",
        "diagnostic_notes": "",
        "topic": "",
        "raw_response": raw_response,
    }
    current_field: str | None = None

    for raw_line in raw_response.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lowered = line.lower()

        if lowered.startswith("status") or lowered.startswith("correctness status"):
            result["status"] = _parse_status(_line_value(line)) or _line_value(line).lower()
            current_field = None
        elif lowered.startswith("is correct"):
            is_correct = _parse_bool(_line_value(line))
            result["is_correct"] = is_correct
            if is_correct is True:
                result["status"] = "correct"
            elif is_correct is False:
                result["status"] = "incorrect"
            current_field = None
        elif lowered.startswith("feedback"):
            result["feedback"] = _line_value(line)
            current_field = "feedback"
        elif lowered.startswith("what went well"):
            result["what_went_well"] = _line_value(line)
            current_field = "what_went_well"
        elif lowered.startswith("what is missing") or lowered.startswith("missing/confused"):
            result["what_is_missing_or_confused"] = _line_value(line)
            current_field = "what_is_missing_or_confused"
        elif lowered.startswith("expected answer") or lowered.startswith("correct answer"):
            result["expected_answer"] = _line_value(line)
            result["correct_answer"] = result["expected_answer"]
            current_field = "expected_answer"
        elif lowered.startswith("explanation"):
            result["explanation"] = _line_value(line)
            current_field = "explanation"
        elif lowered.startswith("recommended next step") or lowered.startswith("next step"):
            result["recommended_next_step"] = _line_value(line)
            current_field = "recommended_next_step"
        elif lowered.startswith("diagnostic notes") or lowered.startswith("diagnostic"):
            result["diagnostic_notes"] = _line_value(line)
            current_field = "diagnostic_notes"
        elif lowered.startswith("topic"):
            result["topic"] = _line_value(line)
            current_field = "topic"
        elif current_field:
            result[current_field] = f"{result[current_field]} {line}".strip()
            if current_field == "expected_answer":
                result["correct_answer"] = result["expected_answer"]

    if not result["status"]:
        result["status"] = "correct" if result["is_correct"] is True else "incorrect" if result["is_correct"] is False else "incorrect"
    if result["is_correct"] is None:
        result["is_correct"] = result["status"] == "correct"
    if not result["feedback"]:
        feedback_parts = [
            result["what_went_well"],
            result["what_is_missing_or_confused"],
            result["explanation"],
            result["recommended_next_step"],
        ]
        result["feedback"] = " ".join(part for part in feedback_parts if part).strip() or raw_response.strip()
    return result


def generate_quiz(
    context: str | list[dict[str, Any]],
    student_profile: str,
    question_count: int = 5,
    quiz_topic: str | None = None,
) -> dict[str, Any]:
    """Generate quiz questions from document context."""
    context_text = _context_from_input(context)
    if question_count <= 0:
        raise QuizError("Question count must be greater than zero.")

    prompt = build_quiz_prompt(context_text, student_profile, question_count, quiz_topic)
    raw_response = generate_response(prompt)
    return parse_quiz_response(raw_response)


def generate_grounded_quiz(
    quiz_topic: str,
    student_profile: str,
    question_count: int = 5,
    top_k: int | None = None,
    document_id: int | None = None,
) -> dict[str, Any]:
    """Generate quiz questions from retrieved document chunks."""
    cleaned_topic = quiz_topic.strip()
    if not cleaned_topic:
        raise QuizError("Quiz topic cannot be empty.")
    if question_count <= 0:
        raise QuizError("Question count must be greater than zero.")

    query_embedding = embed_query(cleaned_topic)
    chunks = search_chunks(query_embedding, top_k or TOP_K_CHUNKS, document_id=document_id)
    if not any(chunk.get("text", "").strip() for chunk in chunks):
        return {
            "questions": [],
            "raw_response": INSUFFICIENT_CONTEXT_RESPONSE,
            "sources": [],
            "profile": student_profile,
            "document_id": document_id,
        }

    quiz = generate_quiz(
        chunks,
        student_profile=student_profile,
        question_count=question_count,
        quiz_topic=cleaned_topic,
    )
    quiz.update(
        {
            "sources": chunks,
            "profile": student_profile,
            "document_id": document_id,
        }
    )
    return quiz


def correct_answer(
    question: str,
    expected_answer: str | None,
    student_answer: str,
    context: str | list[dict[str, Any]],
    student_profile: str,
) -> dict[str, Any]:
    """Correct a learner answer using document context."""
    if not question.strip():
        raise QuizError("Question cannot be empty.")
    if not student_answer.strip():
        raise QuizError("Student answer cannot be empty.")

    context_text = _context_from_input(context)
    prompt = build_correction_prompt(
        question=question,
        expected_answer=expected_answer,
        student_answer=student_answer,
        context=context_text,
        student_profile=student_profile,
    )
    raw_response = generate_response(prompt)
    return parse_correction_response(raw_response)
