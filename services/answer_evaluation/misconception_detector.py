"""Rule-based misconception detection for student answers."""

from dataclasses import dataclass
from typing import Iterable

from services.answer_evaluation.concept_coverage import normalize_text
from services.answer_evaluation.misconception_patterns import (
    MISCONCEPTION_PATTERNS,
    MisconceptionPattern,
)


@dataclass(frozen=True)
class MisconceptionDetectionResult:
    """Result from rule-based misconception detection."""

    misconception_detected: bool
    misconception_name: str | None = None
    reason: str | None = None
    confidence: float = 0.0
    matched_pattern: str | None = None


class MisconceptionDetector:
    """Detect known misconception patterns with simple phrase rules."""

    def __init__(self, patterns: Iterable[MisconceptionPattern] | None = None) -> None:
        self.patterns = list(patterns or MISCONCEPTION_PATTERNS)

    def detect(
        self,
        student_answer: str,
        topic: str | None = None,
    ) -> MisconceptionDetectionResult:
        """Return the first matching misconception for the answer and topic."""
        normalized_answer = normalize_text(student_answer)
        normalized_topic = normalize_text(topic or "")

        for pattern in self.patterns:
            if normalized_topic and normalize_text(pattern.topic) != normalized_topic:
                continue
            for phrase in pattern.phrases:
                normalized_phrase = normalize_text(phrase)
                if normalized_phrase and normalized_phrase in normalized_answer:
                    return MisconceptionDetectionResult(
                        misconception_detected=True,
                        misconception_name=pattern.name,
                        reason=pattern.reason,
                        confidence=0.9,
                        matched_pattern=phrase,
                    )

        return MisconceptionDetectionResult(misconception_detected=False)
