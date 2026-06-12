import pytest

import services.lesson_map as lesson_map
from prompts import build_lesson_map_prompt
from services.lesson_map import LessonMapError, generate_lesson_map, parse_lesson_map_response


def test_empty_context_rejected():
    with pytest.raises(LessonMapError, match="context cannot be empty"):
        generate_lesson_map("   ")


def test_prompt_includes_required_sections():
    prompt = build_lesson_map_prompt("Variables store values.", "secondary school")

    assert "using only the provided document context" in prompt
    assert "Title:" in prompt
    assert "Main Topics:" in prompt
    assert "Key Concepts:" in prompt
    assert "Difficult Terms:" in prompt
    assert "Possible Questions:" in prompt
    assert "Variables store values." in prompt
    assert "simple words" in prompt


def test_prompt_uses_university_profile_style():
    prompt = build_lesson_map_prompt("Binary search halves a sorted array.", "University CS")

    assert "technical terms" in prompt
    assert "precise reasoning" in prompt


def test_successful_lesson_map_returns_required_keys(monkeypatch):
    raw = """
Title:
Variables
Main Topics:
- Variables
- Assignment
Key Concepts:
- Names store values
Difficult Terms:
- Identifier
Possible Questions:
- What is a variable?
"""
    monkeypatch.setattr(lesson_map, "generate_response", lambda prompt: raw)

    result = generate_lesson_map(
        [{"text": "Variables store values.", "metadata": {"chunk_index": 0}}],
        student_profile="university CS",
    )

    assert result["title"] == "Variables"
    assert result["main_topics"] == ["Variables", "Assignment"]
    assert result["key_concepts"] == ["Names store values"]
    assert result["difficult_terms"] == ["Identifier"]
    assert result["possible_questions"] == ["What is a variable?"]


def test_markdown_heading_response_is_structured():
    raw = """
Here is the lesson map:

**Title:** **Photosynthesis**

**Main Topics:**
* Plant food
* Oxygen

**Key Concepts:**
* Plants use light

**Difficult Terms:**
* Carbon dioxide

**Possible Questions:**
* Why do plants need light?

Note: Keep it simple.
"""

    result = parse_lesson_map_response(raw)

    assert result["title"] == "Photosynthesis"
    assert result["main_topics"] == ["Plant food", "Oxygen"]
    assert result["key_concepts"] == ["Plants use light"]
    assert result["difficult_terms"] == ["Carbon dioxide"]
    assert result["possible_questions"] == ["Why do plants need light?"]


def test_empty_chunk_context_rejected():
    with pytest.raises(LessonMapError, match="context cannot be empty"):
        generate_lesson_map([{"text": "   ", "metadata": {"chunk_index": 0}}])


def test_raw_response_is_preserved(monkeypatch):
    raw = "Unstructured lesson map text"
    monkeypatch.setattr(lesson_map, "generate_response", lambda prompt: raw)

    result = generate_lesson_map("Some document context")

    assert result["raw_response"] == raw
    assert result["title"] == "Lesson Map"
    assert result["main_topics"] == []
