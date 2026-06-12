"""Deterministic feedback generation for answer evaluation results."""

from services.answer_evaluation.models import EvaluationLabel


class FeedbackGenerator:
    """Generate student-friendly feedback from evaluation labels."""

    def generate_feedback(
        self,
        label: EvaluationLabel,
        score: float,
        missing_concepts: list[str] | None = None,
        misconception_detected: bool = False,
        learning_level: str | None = None,
    ) -> str:
        """Return deterministic feedback for an evaluation outcome."""
        level = self._learning_level(learning_level)
        concepts = self._clean_concepts(missing_concepts)

        if level == "beginner":
            return self._beginner_feedback(label, concepts, misconception_detected)
        if level == "advanced":
            return self._advanced_feedback(label, concepts, misconception_detected)
        return self._default_feedback(label, concepts, misconception_detected)

    def _learning_level(self, learning_level: str | None) -> str:
        normalized = (learning_level or "").strip().lower()
        if normalized in {"secondary", "secondary school", "beginner", "school"}:
            return "beginner"
        if normalized in {"university", "university cs", "advanced", "cs", "computer science"}:
            return "advanced"
        return "default"

    def _clean_concepts(self, missing_concepts: list[str] | None) -> list[str]:
        return [concept.strip() for concept in missing_concepts or [] if concept.strip()]

    def _concept_text(self, concepts: list[str]) -> str:
        if not concepts:
            return ""
        if len(concepts) == 1:
            return concepts[0]
        return ", ".join(concepts[:-1]) + f", and {concepts[-1]}"

    def _default_feedback(
        self,
        label: EvaluationLabel,
        concepts: list[str],
        misconception_detected: bool,
    ) -> str:
        if label == EvaluationLabel.MISCONCEPTION or misconception_detected:
            return (
                "Your answer shows a misunderstanding. Compare it with the expected idea "
                "and correct the confused part."
            )
        if label == EvaluationLabel.CORRECT:
            return "Good answer. You understood the main idea."
        if label == EvaluationLabel.PARTIALLY_CORRECT:
            return "Your answer is on the right track, but it may be incomplete."
        if label == EvaluationLabel.MISSING_KEY_CONCEPT:
            if concepts:
                return f"Your answer misses an important key concept: {self._concept_text(concepts)}."
            return "Your answer misses an important key concept."
        if label == EvaluationLabel.INCORRECT:
            return (
                "Your answer does not match the expected idea well. "
                "Review the concept and try again."
            )
        if label == EvaluationLabel.OFF_TOPIC:
            return "Your answer seems off-topic. Re-read the question and answer the expected concept."
        return "Review the expected idea and try again."

    def _beginner_feedback(
        self,
        label: EvaluationLabel,
        concepts: list[str],
        misconception_detected: bool,
    ) -> str:
        if label == EvaluationLabel.MISCONCEPTION or misconception_detected:
            return "Something is mixed up in your answer. Check the expected idea and try again."
        if label == EvaluationLabel.CORRECT:
            return "Good answer. You got the main idea."
        if label == EvaluationLabel.PARTIALLY_CORRECT:
            return "You are close, but one part may be missing."
        if label == EvaluationLabel.MISSING_KEY_CONCEPT:
            if concepts:
                return f"Your answer is missing this important idea: {self._concept_text(concepts)}."
            return "Your answer is missing an important idea."
        if label == EvaluationLabel.INCORRECT:
            return "Your answer does not match the expected idea. Review the concept and try again."
        if label == EvaluationLabel.OFF_TOPIC:
            return "Your answer seems off-topic. Read the question again and answer that question."
        return "Read the expected idea again and try once more."

    def _advanced_feedback(
        self,
        label: EvaluationLabel,
        concepts: list[str],
        misconception_detected: bool,
    ) -> str:
        if label == EvaluationLabel.MISCONCEPTION or misconception_detected:
            return (
                "Your answer suggests a conceptual misunderstanding. Compare your reasoning "
                "with the expected idea and revise the incorrect assumption."
            )
        if label == EvaluationLabel.CORRECT:
            return "Good answer. Your response captures the expected concept."
        if label == EvaluationLabel.PARTIALLY_CORRECT:
            return "Your answer is directionally correct, but the reasoning or detail may be incomplete."
        if label == EvaluationLabel.MISSING_KEY_CONCEPT:
            if concepts:
                return f"Your answer omits key concept coverage: {self._concept_text(concepts)}."
            return "Your answer omits an important key concept from the expected response."
        if label == EvaluationLabel.INCORRECT:
            return (
                "Your answer does not align with the expected concept. "
                "Review the underlying idea and retry with more precise reasoning."
            )
        if label == EvaluationLabel.OFF_TOPIC:
            return "Your answer appears off-topic. Re-read the question and focus on the expected concept."
        return "Compare your response with the expected idea and revise it."


def generate_feedback(
    label: EvaluationLabel,
    score: float,
    missing_concepts: list[str] | None = None,
    misconception_detected: bool = False,
    learning_level: str | None = None,
) -> str:
    """Convenience wrapper for deterministic answer-evaluation feedback."""
    return FeedbackGenerator().generate_feedback(
        label=label,
        score=score,
        missing_concepts=missing_concepts,
        misconception_detected=misconception_detected,
        learning_level=learning_level,
    )
