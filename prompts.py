"""Prompt templates and prompt builders."""

from typing import Any

INSUFFICIENT_CONTEXT_RESPONSE = (
    "The uploaded material does not contain enough information to answer this."
)

ASK_MODE_INSUFFICIENT_CONTEXT_RESPONSE = (
    "I could not find enough relevant information in the uploaded document to answer this confidently. "
    "Try asking about a topic that appears in the document, or upload a more complete file."
)

GROUNDING_INSTRUCTION = (
    "Answer only from the provided document context. "
    "If the context is insufficient, say the uploaded material does not contain enough information."
)

SECONDARY_SCHOOL_ANSWER_PROMPT = (
    "Use simple words, short steps, and everyday examples."
)

UNIVERSITY_CS_ANSWER_PROMPT = (
    "Use technical terms, precise reasoning, comparisons, and code examples when useful."
)

LESSON_MAP_PROMPT = (
    "Create a lesson map using only the provided document context."
)
EXPLANATION_PROMPT = (
    "Explain the requested topic using only the provided document context."
)
QUIZ_PROMPT = "Create quiz questions using only the provided document context."
CORRECTION_PROMPT = "Correct the learner answer using only the provided document context."


def profile_style(student_profile: str) -> str:
    """Return style instructions for a learner profile."""
    normalized = student_profile.strip().lower()
    if normalized in {"secondary", "secondary school", "school"}:
        return SECONDARY_SCHOOL_ANSWER_PROMPT
    if normalized in {"university cs", "university", "cs", "computer science"}:
        return UNIVERSITY_CS_ANSWER_PROMPT
    return SECONDARY_SCHOOL_ANSWER_PROMPT


def build_grounded_qa_prompt(
    question: str,
    context_chunks: list[dict[str, Any]],
    student_profile: str,
    response_language: str | None = None,
) -> str:
    """Build a concise grounded Q&A prompt."""
    context = "\n\n".join(
        f"[Source {index + 1}]\n{chunk.get('text', '').strip()}"
        for index, chunk in enumerate(context_chunks)
        if chunk.get("text", "").strip()
    )
    language_instruction = ""
    if response_language == "fr":
        language_instruction = "\nAnswer in French."
    elif response_language == "en":
        language_instruction = "\nAnswer in English."

    return (
        f"{GROUNDING_INSTRUCTION}\n\n"
        f"Style: {profile_style(student_profile)}{language_instruction}\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{question.strip()}\n\n"
        "Answer:"
    )


def build_lesson_map_prompt(
    context: str,
    student_profile: str | None = None,
) -> str:
    """Build a grounded lesson map prompt."""
    style = f"\nStyle: {profile_style(student_profile)}" if student_profile else ""
    return (
        f"{LESSON_MAP_PROMPT}{style}\n\n"
        "Return this structure:\n"
        "Title:\n"
        "Main Topics:\n"
        "- ...\n"
        "Key Concepts:\n"
        "- ...\n"
        "Difficult Terms:\n"
        "- ...\n"
        "Possible Questions:\n"
        "- ...\n\n"
        f"Context:\n{context.strip()}"
    )


def build_explanation_prompt(
    topic: str,
    context_chunks: list[dict[str, Any]],
    student_profile: str,
    response_language: str | None = None,
) -> str:
    """Build a grounded explanation prompt for a learner profile."""
    context = "\n\n".join(
        f"[Source {index + 1}]\n{chunk.get('text', '').strip()}"
        for index, chunk in enumerate(context_chunks)
        if chunk.get("text", "").strip()
    )
    language_instruction = ""
    if response_language == "fr":
        language_instruction = "\nWrite the explanation in French."
    elif response_language == "en":
        language_instruction = "\nWrite the explanation in English."

    normalized_profile = student_profile.strip().lower()
    if normalized_profile in {"university cs", "university", "cs", "computer science"}:
        structure = (
            "Keep the whole explanation under 450 words. Prefer concise bullets or short numbered sections.\n"
            "Use this structure:\n"
            "1. Precise definition\n"
            "2. Core idea\n"
            "3. Step-by-step explanation\n"
            "4. Technical example\n"
            "5. Edge case/common mistake\n"
            "6. Practice question\n\n"
            "Use correct CS vocabulary, state assumptions, explain why it works, "
            "Mention Complexity/trade-off only if directly supported and essential, "
            "and include at most one small code or pseudocode snippet only when useful."
        )
    else:
        structure = (
            "Keep the whole explanation under 300 words.\n"
            "Use this structure:\n"
            "1. Simple answer\n"
            "2. Step-by-step explanation\n"
            "3. Everyday example\n"
            "4. Difficult words\n"
            "5. Remember this\n"
            "6. One small question\n\n"
            "Use simple words, short sentences, one idea at a time, and no unnecessary technical vocabulary."
        )

    return (
        f"{EXPLANATION_PROMPT}\n"
        f"{GROUNDING_INSTRUCTION}\n\n"
        f"Style: {profile_style(student_profile)}{language_instruction}\n\n"
        f"{structure}\n\n"
        f"Context:\n{context}\n\n"
        f"Topic or request:\n{topic.strip()}\n\n"
        "Explanation:"
    )


def build_quiz_prompt(
    context: str,
    student_profile: str,
    question_count: int,
    quiz_topic: str | None = None,
) -> str:
    """Build a grounded quiz generation prompt."""
    normalized_profile = student_profile.strip().lower()
    if normalized_profile in {"university cs", "university", "cs", "computer science"}:
        profile_guidance = (
            "Use technical vocabulary, concept reasoning, code or pseudocode when useful, "
            "complexity/trade-off questions when relevant, edge cases, mistake detection, "
            "and transfer questions for related CS problems."
        )
    else:
        profile_guidance = (
            "Use simple language and short questions. Focus mostly on recall, explanation, "
            "and simple application. Include simple mistake-detection when possible. "
            "Avoid complex wording and university-level assumptions."
        )
    topic_instruction = f"Quiz topic: {quiz_topic.strip()}\n" if quiz_topic and quiz_topic.strip() else ""

    return (
        f"{QUIZ_PROMPT}\n"
        f"Style: {profile_style(student_profile)}\n"
        f"{profile_guidance}\n"
        f"Question count: {question_count}\n\n"
        f"{topic_instruction}"
        "Use a balanced mix when possible: recall, explanation, application, comparison, "
        "mistake_detection, transfer, and reflection.\n"
        "The quiz should reveal strong points, weak points, confusion, missing prerequisite knowledge, "
        "level of understanding, need for simpler explanation, and need for more practice.\n\n"
        "Every item must include actual question text. Do not return only labels like Question 1.\n"
        "Return each question in this structure:\n"
        "Question 1:\n"
        "Question Text:\n"
        "Type:\n"
        "Expected Answer:\n"
        "Difficulty:\n"
        "Skill Tested:\n"
        "Source Relevance:\n\n"
        f"Context:\n{context.strip()}"
    )


def build_correction_prompt(
    question: str,
    expected_answer: str | None,
    student_answer: str,
    context: str,
    student_profile: str,
) -> str:
    """Build a grounded answer correction prompt."""
    answer_key = expected_answer.strip() if expected_answer else "Use the context as the answer key."
    normalized_profile = student_profile.strip().lower()
    if normalized_profile in {"university cs", "university", "cs", "computer science"}:
        profile_guidance = (
            "Be precise. Identify reasoning errors, missing assumptions, edge cases, "
            "complexity or trade-off issues when relevant, and suggest focused practice."
        )
    else:
        profile_guidance = (
            "Be gentle and concrete. Use simple words, short feedback, and one clear next step. "
            "Avoid technical vocabulary unless the source uses it."
        )

    return (
        f"{CORRECTION_PROMPT}\n"
        f"{GROUNDING_INSTRUCTION}\n"
        "Do not use unsupported general knowledge. If the context is insufficient, say so clearly.\n\n"
        f"Style: {profile_style(student_profile)}\n"
        f"Feedback guidance: {profile_guidance}\n\n"
        "Return this structure:\n"
        "Status: correct | partial | incorrect\n"
        "What Went Well:\n"
        "What Is Missing Or Confused:\n"
        "Expected Answer:\n"
        "Explanation:\n"
        "Recommended Next Step:\n"
        "Diagnostic Notes:\n"
        "Topic:\n\n"
        f"Question:\n{question.strip()}\n\n"
        f"Expected Answer:\n{answer_key}\n\n"
        f"Student Answer:\n{student_answer.strip()}\n\n"
        f"Context:\n{context.strip()}"
    )
