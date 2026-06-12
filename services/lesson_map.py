"""Lesson map generation."""

from typing import Any

from prompts import build_lesson_map_prompt
from services.llm import generate_response

LESSON_MAP_KEYS = (
    "title",
    "main_topics",
    "key_concepts",
    "difficult_terms",
    "possible_questions",
)


class LessonMapError(ValueError):
    """Raised when lesson map input is invalid."""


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
        raise LessonMapError("Lesson map context cannot be empty.")
    return cleaned


def _empty_lesson_map(raw_response: str) -> dict[str, Any]:
    return {
        "title": "",
        "main_topics": [],
        "key_concepts": [],
        "difficult_terms": [],
        "possible_questions": [],
        "raw_response": raw_response,
    }


def _normalize_heading(line: str) -> str | None:
    heading = line.strip().strip("#").strip("*").strip().rstrip(":").lower()
    return {
        "title": "title",
        "main topics": "main_topics",
        "key concepts": "key_concepts",
        "difficult terms": "difficult_terms",
        "possible questions": "possible_questions",
    }.get(heading)


def _split_heading(line: str) -> tuple[str | None, str]:
    cleaned = line.strip().strip("*").strip()
    if ":" not in cleaned:
        return _normalize_heading(cleaned), ""

    heading, value = cleaned.split(":", 1)
    return _normalize_heading(heading), value.strip()


def _clean_item(line: str) -> str:
    return line.removeprefix("-").removeprefix("*").replace("**", "").strip().strip("*").strip()


def parse_lesson_map_response(raw_response: str) -> dict[str, Any]:
    """Parse simple sectioned lesson map text into a stable dictionary."""
    lesson_map = _empty_lesson_map(raw_response)
    current_key: str | None = None

    for raw_line in raw_response.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lowered_line = line.lower()
        if lowered_line.startswith("note:") or lowered_line.startswith("this lesson map"):
            continue

        heading_key, inline_value = _split_heading(line)
        if heading_key:
            current_key = heading_key
            if inline_value:
                if current_key == "title":
                    lesson_map["title"] = _clean_item(inline_value)
                elif current_key in LESSON_MAP_KEYS:
                    lesson_map[current_key].append(_clean_item(inline_value))
            continue

        if current_key == "title":
            lesson_map["title"] = _clean_item(line)
        elif current_key in LESSON_MAP_KEYS:
            item = _clean_item(line)
            if item:
                lesson_map[current_key].append(item)

    if not lesson_map["title"]:
        lesson_map["title"] = "Lesson Map"
    return lesson_map


def generate_lesson_map(
    context: str | list[dict[str, Any]],
    student_profile: str | None = None,
) -> dict[str, Any]:
    """Generate a lesson map from extracted text or document chunks."""
    context_text = _context_from_input(context)
    prompt = build_lesson_map_prompt(context_text, student_profile)
    raw_response = generate_response(prompt)
    return parse_lesson_map_response(raw_response)
