"""Lightweight key-concept coverage checks for answer evaluation."""

from dataclasses import dataclass
import re
from typing import Iterable


CONCEPT_ALIASES = {
    "lifo": [
        "last in first out",
        "last-in first-out",
        "newest first",
        "most recently added",
        "last inserted first removed",
        "most recent item removed first",
    ],
    "fifo": [
        "first in first out",
        "first-in first-out",
        "oldest first",
        "earliest first",
        "first inserted first removed",
        "first item entered",
    ],
    "sorted input": ["sorted list", "ordered input", "ordered list", "sorted array", "ordered array"],
    "base case": ["stopping case", "stop condition", "stopping condition"],
    "stopping condition": ["base case", "stop condition", "stopping case"],
    "no recursive call": ["stops recursive calls", "does not call itself again"],
    "function calls itself": ["self calling function", "calls itself"],
    "smaller problem": ["smaller case", "smaller part"],
    "repeat code": ["repeats code", "repeated execution", "repeats instructions", "run again"],
    "prevent infinite loop": ["does not run forever", "avoid infinite loop", "stop forever"],
    "class blueprint": ["blueprint", "template for objects", "class describes the type"],
    "object instance": ["instance of a class", "created instance", "made from a class"],
    "primary key": ["unique key", "unique identifier"],
    "unique identifier": ["uniquely identifies", "unique id"],
    "foreign key": ["references another table", "links tables", "connects tables"],
    "remove": ["takes out", "take out"],
    "add item": ["adds item", "adds a new item", "puts a new value"],
    "input values": ["pass values", "receive values", "values into the function"],
    "reusable block": ["reusable code", "reuse code"],
    "task": ["job", "specific job"],
    "halve search space": ["throw away half", "discard half", "halves the search space"],
    "multiple values": ["many values", "more than one value"],
    "next pointer": ["points to the next", "link to the next"],
    "change links": ["change pointers", "change links"],
    "no shifting": ["without shifting", "without moving every element"],
    "parent class": ["base class", "superclass"],
    "child class": ["subclass", "derived class"],
    "reuse behavior": ["reuse code", "shared behavior"],
    "extend behavior": ["extend another class", "extends behavior"],
    "control access": ["limit direct access", "controlled methods"],
    "internal state": ["internal data"],
    "labeled examples": ["labeled data", "known answers"],
    "target output": ["known target", "known output"],
}


@dataclass(frozen=True)
class ConceptCoverageResult:
    """Concept coverage details for a student answer."""

    present_concepts: list[str]
    missing_concepts: list[str]
    coverage_ratio: float


def normalize_text(text: str) -> str:
    """Return lowercase alphanumeric text with stable spacing."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def split_concepts(key_concepts: str | Iterable[str] | None) -> list[str]:
    """Return cleaned concepts from a semicolon string or iterable."""
    if key_concepts is None:
        return []
    if isinstance(key_concepts, str):
        raw_concepts = key_concepts.split(";")
    else:
        raw_concepts = key_concepts
    return [concept.strip() for concept in raw_concepts if concept and concept.strip()]


def _concept_variants(concept: str, extra_aliases: dict[str, list[str]] | None = None) -> list[str]:
    normalized = normalize_text(concept)
    variants = [normalized]
    variants.extend(normalize_text(alias) for alias in CONCEPT_ALIASES.get(normalized, []))
    if extra_aliases:
        variants.extend(normalize_text(alias) for alias in extra_aliases.get(normalized, []))
    return [variant for variant in variants if variant]


def _contains_concept(
    student_answer: str,
    concept: str,
    extra_aliases: dict[str, list[str]] | None = None,
) -> bool:
    answer = normalize_text(student_answer)
    answer_tokens = set(answer.split())
    for variant in _concept_variants(concept, extra_aliases):
        variant_tokens = set(variant.split())
        if variant and variant in answer:
            return True
        if variant_tokens and variant_tokens.issubset(answer_tokens):
            return True
    return False


def evaluate_concept_coverage(
    key_concepts: str | Iterable[str] | None,
    student_answer: str,
    extra_aliases: dict[str, list[str]] | None = None,
) -> ConceptCoverageResult:
    """Return present concepts, missing concepts, and coverage ratio."""
    concepts = split_concepts(key_concepts)
    if not concepts:
        return ConceptCoverageResult(
            present_concepts=[],
            missing_concepts=[],
            coverage_ratio=1.0,
        )

    present = [
        concept
        for concept in concepts
        if _contains_concept(student_answer, concept, extra_aliases)
    ]
    missing = [concept for concept in concepts if concept not in present]
    return ConceptCoverageResult(
        present_concepts=present,
        missing_concepts=missing,
        coverage_ratio=len(present) / len(concepts),
    )
