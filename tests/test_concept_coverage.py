from services.answer_evaluation.concept_coverage import (
    evaluate_concept_coverage,
    normalize_text,
    split_concepts,
)


def test_normalize_text_is_lowercase_and_alphanumeric():
    assert normalize_text("Last-In, First-Out!") == "last in first out"


def test_split_concepts_accepts_semicolon_string():
    assert split_concepts("LIFO; push; pop") == ["LIFO", "push", "pop"]


def test_concept_coverage_detects_present_concepts():
    result = evaluate_concept_coverage(
        ["LIFO", "pop"],
        "A stack uses last in first out order and pop removes the top item.",
    )

    assert result.present_concepts == ["LIFO", "pop"]
    assert result.missing_concepts == []
    assert result.coverage_ratio == 1.0


def test_concept_coverage_detects_missing_concepts():
    result = evaluate_concept_coverage(
        ["sorted input", "halve search space"],
        "Binary search checks the middle item.",
    )

    assert result.present_concepts == []
    assert result.missing_concepts == ["sorted input", "halve search space"]
    assert result.coverage_ratio == 0.0


def test_concept_coverage_uses_aliases():
    result = evaluate_concept_coverage(
        ["FIFO"],
        "A queue removes the earliest item first.",
    )

    assert result.present_concepts == ["FIFO"]
    assert result.coverage_ratio == 1.0
