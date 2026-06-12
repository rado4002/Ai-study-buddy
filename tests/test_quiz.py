import json

import pytest

import services.quiz as quiz
from prompts import INSUFFICIENT_CONTEXT_RESPONSE, build_correction_prompt, build_quiz_prompt
from models import QuizResult
from services.quiz import (
    QuizError,
    correct_answer,
    detect_weak_topics,
    generate_focused_review_content,
    generate_grounded_quiz,
    generate_quiz,
    generate_weak_topic_mini_quiz,
)


def _saved_result(topic: str, score: float, feedback: dict | str) -> QuizResult:
    return QuizResult(
        id=None,
        document_id=1,
        profile_id=2,
        question=f"Question about {topic}",
        expected_answer="Expected answer",
        student_answer="Learner answer",
        score=score,
        topic=topic,
        feedback=json.dumps(feedback) if isinstance(feedback, dict) else feedback,
    )


def test_empty_context_rejected():
    with pytest.raises(QuizError, match="context cannot be empty"):
        generate_quiz("   ", "secondary school")


def test_invalid_question_count_rejected():
    with pytest.raises(QuizError, match="greater than zero"):
        generate_quiz("Variables store values.", "secondary school", question_count=0)


def test_quiz_generation_returns_required_keys(monkeypatch):
    raw = """
Question 1: What is a variable?
Answer: A named storage location for a value.
Topic: Variables
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_quiz("Variables store values.", "university CS", question_count=1)

    assert set(result) == {"questions", "raw_response"}
    assert result["questions"][0]["question"] == "What is a variable?"
    assert result["questions"][0]["answer"] == "A named storage location for a value."
    assert result["questions"][0]["topic"] == "Variables"
    assert result["raw_response"] == raw


def test_structured_quiz_fields_are_parsed(monkeypatch):
    raw = """
Question 1: Why does binary search need sorted input?
Type: Mistake detection
Expected Answer: Without sorted input, discarding half may remove the target.
Difficulty: medium
Skill Tested: mistake_detection
Source Relevance: Uses the sorted array assumption from the source.
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_quiz("Binary search uses sorted arrays.", "university CS", question_count=1)
    question = result["questions"][0]

    assert question["question_type"] == "Mistake detection"
    assert question["expected_answer"] == "Without sorted input, discarding half may remove the target."
    assert question["answer"] == question["expected_answer"]
    assert question["difficulty"] == "medium"
    assert question["skill_tested"] == "mistake_detection"
    assert question["source_relevance"] == "Uses the sorted array assumption from the source."


def test_question_text_field_replaces_generic_question_heading(monkeypatch):
    raw = """
Question 1: Question 1
Question Text: What does a plant need for photosynthesis?
Type: Recall
Expected Answer: Sunlight, water, and carbon dioxide.
Difficulty: easy
Skill Tested: recall
Source Relevance: Uses the source details about photosynthesis inputs.
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_quiz("Plants use light, water, and carbon dioxide.", "secondary school", question_count=1)

    assert result["questions"][0]["question"] == "What does a plant need for photosynthesis?"


def test_markdown_question_heading_uses_following_question_text(monkeypatch):
    raw = """
**Question 1:**
Why does binary search halve the search interval?
**Type:** Explanation
**Expected Answer:** Because sorted order lets it discard one half safely.
**Difficulty:** medium
**Skill Tested:** explanation
**Source Relevance:** Uses the sorted interval behavior from the source.
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_quiz("Binary search halves a sorted interval.", "university CS", question_count=1)
    question = result["questions"][0]

    assert question["question"] == "Why does binary search halve the search interval?"
    assert question["question_type"] == "Explanation"
    assert question["expected_answer"] == "Because sorted order lets it discard one half safely."


def test_secondary_school_prompt_style():
    prompt = build_quiz_prompt("Fractions are parts of a whole.", "secondary school", 3)

    assert "using only the provided document context" in prompt
    assert "simple words" in prompt
    assert "Question count: 3" in prompt
    assert "Question Text:" in prompt
    assert "Type:" in prompt
    assert "Expected Answer:" in prompt
    assert "Difficulty:" in prompt
    assert "Skill Tested:" in prompt
    assert "Source Relevance:" in prompt
    assert "Do not return only labels like Question 1" in prompt
    assert "recall, explanation" in prompt
    assert "mistake_detection" in prompt
    assert "avoid complex wording" in prompt.lower()


def test_university_cs_prompt_style():
    prompt = build_quiz_prompt("A stack is LIFO.", "university CS", 2, "stacks")

    assert "technical terms" in prompt
    assert "code examples" in prompt
    assert "complexity/trade-off" in prompt
    assert "transfer" in prompt
    assert "Quiz topic: stacks" in prompt
    assert "A stack is LIFO." in prompt


def test_grounded_quiz_no_context_returns_insufficient_context(monkeypatch):
    monkeypatch.setattr(quiz, "embed_query", lambda topic: [1.0, 0.0])
    monkeypatch.setattr(quiz, "search_chunks", lambda embedding, top_k, **kwargs: [])

    result = generate_grounded_quiz("fractions", "secondary school", document_id=7)

    assert result == {
        "questions": [],
        "raw_response": INSUFFICIENT_CONTEXT_RESPONSE,
        "sources": [],
        "profile": "secondary school",
        "document_id": 7,
    }


def test_grounded_quiz_uses_document_scoped_retrieval(monkeypatch):
    chunks = [
        {
            "text": "Binary search halves a sorted array.",
            "metadata": {"document_id": 12, "chunk_index": 0},
            "distance": 0.1,
        }
    ]
    captured = {}
    raw = """
Question 1: What does binary search halve?
Expected Answer: The search interval.
Difficulty: easy
Skill Tested: recall
Source Relevance: Search interval detail.
"""

    monkeypatch.setattr(quiz, "embed_query", lambda topic: [0.3, 0.7])

    def fake_search_chunks(embedding, top_k, **kwargs):
        captured["document_id"] = kwargs.get("document_id")
        return chunks

    monkeypatch.setattr(quiz, "search_chunks", fake_search_chunks)
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_grounded_quiz(
        "binary search",
        "university CS",
        question_count=1,
        document_id=12,
    )

    assert captured["document_id"] == 12
    assert result["sources"] == chunks
    assert result["document_id"] == 12
    assert result["questions"][0]["skill_tested"] == "recall"


def test_raw_quiz_output_is_preserved(monkeypatch):
    raw = "Unstructured quiz text"
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = generate_quiz("Some source context.", "secondary school", question_count=1)

    assert result["questions"] == []
    assert result["raw_response"] == raw


def test_empty_student_answer_rejected():
    with pytest.raises(QuizError, match="Student answer cannot be empty"):
        correct_answer(
            question="What is a stack?",
            expected_answer="LIFO structure",
            student_answer="   ",
            context="A stack uses last-in, first-out ordering.",
            student_profile="university CS",
        )


def test_correction_prompt_uses_profile_and_context():
    prompt = build_correction_prompt(
        question="What is a fraction?",
        expected_answer="Part of a whole.",
        student_answer="A piece.",
        context="Fractions represent parts of a whole.",
        student_profile="secondary school",
    )

    assert "using only the provided document context" in prompt
    assert "Do not use unsupported general knowledge" in prompt
    assert "Status: correct | partial | incorrect" in prompt
    assert "What Went Well:" in prompt
    assert "What Is Missing Or Confused:" in prompt
    assert "Recommended Next Step:" in prompt
    assert "Diagnostic Notes:" in prompt
    assert "simple words" in prompt
    assert "Fractions represent parts of a whole." in prompt
    assert "A piece." in prompt


def test_answer_correction_returns_required_keys(monkeypatch):
    raw = """
Status: correct
What Went Well: You identified LIFO ordering.
What Is Missing Or Confused: Nothing important is missing.
Expected Answer: A stack removes the last added item first.
Explanation: The last item pushed is the first item popped.
Recommended Next Step: Try one push/pop trace.
Diagnostic Notes: Strong understanding of ordering.
Topic: Stacks
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = correct_answer(
        question="How does a stack work?",
        expected_answer="A stack is LIFO.",
        student_answer="It removes the last item first.",
        context=[{"text": "Stacks use last-in, first-out ordering."}],
        student_profile="university CS",
    )

    assert result["status"] == "correct"
    assert result["is_correct"] is True
    assert result["what_went_well"] == "You identified LIFO ordering."
    assert result["what_is_missing_or_confused"] == "Nothing important is missing."
    assert result["expected_answer"] == "A stack removes the last added item first."
    assert result["correct_answer"] == result["expected_answer"]
    assert result["explanation"] == "The last item pushed is the first item popped."
    assert result["recommended_next_step"] == "Try one push/pop trace."
    assert result["diagnostic_notes"] == "Strong understanding of ordering."
    assert result["topic"] == "Stacks"
    assert result["raw_response"] == raw


def test_partial_correction_status_is_parsed(monkeypatch):
    raw = """
Status: partial
What Went Well: You named sorted input.
What Is Missing Or Confused: You did not explain why unsorted input breaks elimination.
Expected Answer: Binary search needs sorted input so each comparison can discard one half safely.
Explanation: Without ordering, the target could be in the discarded half.
Recommended Next Step: Trace binary search on an unsorted list.
Diagnostic Notes: Good recall, incomplete reasoning.
Topic: Binary search
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = correct_answer(
        question="Why does binary search need sorted input?",
        expected_answer="Sorted input lets it discard half safely.",
        student_answer="Because it has to be sorted.",
        context="Binary search uses sorted order to remove half the search space.",
        student_profile="university CS",
    )

    assert result["status"] == "partial"
    assert result["is_correct"] is False
    assert result["what_is_missing_or_confused"] == (
        "You did not explain why unsorted input breaks elimination."
    )


def test_legacy_yes_no_correction_still_maps_status(monkeypatch):
    raw = """
Is Correct: no
Feedback: The uploaded material does not contain enough information to verify this.
Correct Answer: Not enough context.
Topic: Context
"""
    monkeypatch.setattr(quiz, "generate_response", lambda prompt: raw)

    result = correct_answer(
        question="What causes this effect?",
        expected_answer=None,
        student_answer="A hidden cause.",
        context="The source only names the effect.",
        student_profile="secondary school",
    )

    assert result["status"] == "incorrect"
    assert result["is_correct"] is False
    assert "does not contain enough information" in result["feedback"]


def test_detect_weak_topics_groups_by_topic_and_scores_statuses():
    results = [
        _saved_result(
            "Binary Search",
            0.0,
            {
                "status": "incorrect",
                "difficulty": "hard",
                "question_type": "Mistake Detection",
                "skill_tested": "reasoning",
                "what_is_missing_or_confused": "Sorted input assumption is missing.",
                "source_reference": "binary.txt, chunk 2",
            },
        ),
        _saved_result(
            "Binary Search",
            0.5,
            {
                "status": "partial",
                "difficulty": "medium",
                "what_is_missing_or_confused": "Explains sorted input but not safe elimination.",
            },
        ),
        _saved_result("Stacks", 1.0, {"status": "correct", "difficulty": "easy"}),
    ]

    weak_topics = detect_weak_topics(results)
    binary = weak_topics[0]

    assert binary["topic"] == "Binary Search"
    assert binary["total_questions"] == 2
    assert binary["correct"] == 0
    assert binary["partial"] == 1
    assert binary["incorrect"] == 1
    assert binary["average_score"] == 0.25
    assert binary["repeated_mistakes"] == 2
    assert binary["difficulty_signal"] == 0.75
    assert binary["weakness_level"] == "high"
    assert "Sorted input assumption is missing." in binary["main_confusions"]
    assert binary["source_refs"] == ["binary.txt, chunk 2"]
    assert binary["question_types"] == ["Mistake Detection", "Recall"]


def test_detect_weak_topics_handles_empty_results():
    assert detect_weak_topics([]) == []


def test_focused_review_content_uses_secondary_profile_structure():
    weak_topics = [
        {
            "topic": "Fractions",
            "weakness_level": "medium",
            "total_questions": 2,
            "repeated_mistakes": 1,
            "average_score": 0.5,
            "main_confusions": ["Mixed numerator and denominator."],
            "source_refs": ["fractions.txt, chunk 0"],
            "recommended_focus": "Review the parts of a fraction.",
        }
    ]

    review = generate_focused_review_content(
        weak_topics,
        "Secondary School",
        [{"text": "Fractions show parts of a whole.", "metadata": {"file_name": "fractions.txt", "chunk_index": 0}}],
    )

    assert review[0]["topic_name"] == "Fractions"
    assert review[0]["weakness_level"] == "medium"
    assert "small steps" in review[0]["explanation"]
    assert review[0]["common_mistake"] == "Mixed numerator and denominator."
    assert review[0]["source_reference"] == "fractions.txt, chunk 0"
    assert review[0]["mini_quiz_seed_notes"] == "Review the parts of a fraction."


def test_focused_review_content_reports_insufficient_context():
    weak_topics = [
        {
            "topic": "Stacks",
            "weakness_level": "high",
            "total_questions": 1,
            "repeated_mistakes": 1,
            "average_score": 0.0,
            "main_confusions": [],
            "source_refs": [],
        }
    ]

    review = generate_focused_review_content(weak_topics, "University CS", "")

    assert review[0]["explanation"] == INSUFFICIENT_CONTEXT_RESPONSE
    assert review[0]["key_points"] == []
    assert "uploaded material" in review[0]["how_to_fix"]


def test_weak_topic_mini_quiz_targets_review_confusion():
    weak_topics = [
        {
            "topic": "Binary Search",
            "weakness_level": "high",
            "main_confusions": ["Forgot sorted input."],
            "source_refs": ["binary.txt, chunk 1"],
        }
    ]
    review = [
        {
            "topic_name": "Binary Search",
            "source_reference": "binary.txt, chunk 1",
            "common_mistake": "Forgot sorted input.",
        }
    ]

    mini_quiz = generate_weak_topic_mini_quiz(
        weak_topics,
        review,
        "University CS",
        "Binary search works on sorted arrays by discarding half.",
    )

    assert len(mini_quiz["questions"]) == 3
    assert {question["topic"] for question in mini_quiz["questions"]} == {"Binary Search"}
    assert mini_quiz["questions"][1]["question_type"] == "Mistake Detection"
    assert "Forgot sorted input." in mini_quiz["questions"][1]["question"]
    assert mini_quiz["questions"][2]["question_type"] == "Transfer"
    assert mini_quiz["questions"][0]["source_relevance"] == "binary.txt, chunk 1"


def test_weak_topic_mini_quiz_handles_insufficient_context():
    weak_topics = [{"topic": "Stacks", "weakness_level": "medium"}]

    mini_quiz = generate_weak_topic_mini_quiz(weak_topics, [], "Secondary School", [])

    assert mini_quiz["questions"] == []
    assert mini_quiz["raw_response"] == INSUFFICIENT_CONTEXT_RESPONSE
