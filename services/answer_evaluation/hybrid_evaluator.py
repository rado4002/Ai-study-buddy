"""Hybrid evaluator combining similarity, concepts, and misconception rules."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from services.answer_evaluation.concept_coverage import (
    ConceptCoverageResult,
    evaluate_concept_coverage,
    split_concepts,
)
from services.answer_evaluation.evaluator_interface import AnswerEvaluator
from services.answer_evaluation.feedback_generator import FeedbackGenerator
from services.answer_evaluation.misconception_detector import MisconceptionDetector
from services.answer_evaluation.misconception_patterns import MisconceptionPattern
from services.answer_evaluation.models import (
    AnswerEvaluationInput,
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)
from services.answer_evaluation.similarity_evaluator import SimilarityAnswerEvaluator


CURRENT_HYBRID_POLICY = "current_hybrid_v2"
SEMANTIC_CORRECT_GUARD_POLICY = "semantic_correct_guard"
CONSERVATIVE_MISSING_CONCEPT_POLICY = "conservative_missing_concept"
SEMANTIC_OFFTOPIC_GUARD_POLICY = "semantic_offtopic_guard"
MISCONCEPTION_FIRST_GUARDED_POLICY = "misconception_first_guarded"
COMBINED_SEMANTIC_HYBRID_POLICY = "combined_semantic_hybrid"
OFF_TOPIC_BOUNDARY_RELAXED_POLICY = "off_topic_boundary_relaxed"
MISSING_CONCEPT_CONSERVATIVE_V2_POLICY = "missing_concept_conservative_v2"
CONCEPT_ALIAS_EXPANSION_V2_POLICY = "concept_alias_expansion_v2"
MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY = "misconception_pattern_expansion_v2"
COMBINED_BOUNDARY_REFINEMENT_V2_POLICY = "combined_boundary_refinement_v2"
OFF_TOPIC_STRICT_UNRELATED_V2_POLICY = "off_topic_strict_unrelated_v2"
OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY = "off_topic_related_fallback_incorrect_v2"
OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY = "off_topic_concept_overlap_guard_v2"
OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY = "off_topic_semantic_margin_guard_v2"
OFF_TOPIC_COMBINED_GUARD_V2_POLICY = "off_topic_combined_guard_v2"
CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY = "correct_guard_then_offtopic_relaxation"
SEMANTIC_CORRECT_MARGIN_GUARD_POLICY = "semantic_correct_margin_guard"
MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY = "missing_incorrect_boundary_guard_v1"
CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY = "concept_supported_correct_guard"
CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY = "correct_preserving_offtopic_combined"

HYBRID_POLICIES = [
    CURRENT_HYBRID_POLICY,
    SEMANTIC_CORRECT_GUARD_POLICY,
    CONSERVATIVE_MISSING_CONCEPT_POLICY,
    SEMANTIC_OFFTOPIC_GUARD_POLICY,
    MISCONCEPTION_FIRST_GUARDED_POLICY,
    COMBINED_SEMANTIC_HYBRID_POLICY,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    MISSING_CONCEPT_CONSERVATIVE_V2_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
]

BOUNDARY_REFINEMENT_POLICIES = [
    COMBINED_SEMANTIC_HYBRID_POLICY,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    MISSING_CONCEPT_CONSERVATIVE_V2_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
]

OFF_TOPIC_BOUNDARY_POLICIES = [
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
]

CORRECT_PRESERVING_OFFTOPIC_POLICIES = [
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
]

EXPERIMENTAL_CONCEPT_ALIASES = {
    "earliest first": ["first item that entered", "first item entered before later items", "in order"],
    "enqueue": ["add to a queue", "add items", "join the back"],
    "dequeue": ["remove from a queue", "serve the first item", "remove the front item"],
    "pop": ["remove the newest item", "remove the most recent item", "remove the top item"],
    "code": ["program instructions", "instructions", "program"],
    "task": ["calculation", "operation"],
    "middle element": ["middle item", "middle value"],
    "target": ["searched value", "value being searched"],
    "ordered": ["sequence", "in order"],
    "index": ["position", "array position"],
    "class": ["type definition", "blueprint"],
    "data": ["attributes", "fields", "state"],
    "behavior": ["methods", "actions"],
    "arrange data": ["put items in order", "order items", "reorder items"],
    "chosen order": ["specific order", "requested order"],
    "ascending or descending": ["ascending", "descending", "smallest to largest", "largest to smallest"],
    "compare values": ["compare items", "compare elements"],
    "relative order": ["order between items", "item order"],
    "vertices": ["nodes"],
    "edges": ["links", "connections"],
    "relationships": ["connections", "links"],
    "protect internal state": ["hide internal data", "protect data"],
    "bundle data and methods": ["combine data and methods", "keep data with methods"],
    "named storage": ["named place", "name for storage"],
    "another table": ["different table", "other table"],
    "references primary key": ["points to a primary key", "matches a primary key"],
}

EXPERIMENTAL_MISCONCEPTION_PATTERNS = [
    MisconceptionPattern(
        topic="Tree",
        name="tree_confused_with_cycle",
        phrases=("circular structure", "points back to itself"),
        reason="Confuses tree hierarchy with a cycle.",
    ),
    MisconceptionPattern(
        topic="Tree",
        name="root_confused_with_leaf",
        phrases=("root is any leaf", "root is a leaf", "root is at the bottom"),
        reason="Confuses the root with leaf nodes.",
    ),
    MisconceptionPattern(
        topic="Graph",
        name="graph_must_be_tree",
        phrases=("graph must always be a tree", "always be a tree", "one root"),
        reason="Confuses general graphs with rooted trees.",
    ),
    MisconceptionPattern(
        topic="Graph",
        name="edge_confused_with_vertex",
        phrases=("edge is the same thing as a vertex", "edge is a vertex"),
        reason="Confuses graph edges with vertices.",
    ),
    MisconceptionPattern(
        topic="Sorting",
        name="sorting_removes_duplicates",
        phrases=("sorting removes all duplicate", "removes duplicate values"),
        reason="Confuses ordering with deleting duplicates.",
    ),
    MisconceptionPattern(
        topic="Sorting",
        name="comparison_checks_empty",
        phrases=("only used to check if the list is empty", "compare if the list is empty"),
        reason="Confuses comparison operations with empty-list checks.",
    ),
    MisconceptionPattern(
        topic="Encapsulation",
        name="encapsulation_public_variables",
        phrases=("every variable must be public", "all variables public"),
        reason="Reverses encapsulation's access-control purpose.",
    ),
    MisconceptionPattern(
        topic="Encapsulation",
        name="encapsulation_direct_internal_access",
        phrases=("all code change internal data directly", "change internal data directly"),
        reason="Contradicts controlled access to internal state.",
    ),
    MisconceptionPattern(
        topic="Variable",
        name="variable_never_changes",
        phrases=("can never change", "never change"),
        reason="Treats a variable as an unchangeable constant.",
    ),
    MisconceptionPattern(
        topic="Variable",
        name="variable_name_changes_value",
        phrases=("name changes the value automatically", "variable name changes the value"),
        reason="Confuses variable names with automatic value changes.",
    ),
    MisconceptionPattern(
        topic="Algorithm",
        name="algorithm_answer_not_steps",
        phrases=("answer itself and not the steps", "answer itself"),
        reason="Confuses an algorithm with only the final answer.",
    ),
    MisconceptionPattern(
        topic="Algorithm",
        name="algorithm_never_stops",
        phrases=("better when it never stops", "never stops"),
        reason="Contradicts termination as a useful algorithm property.",
    ),
    MisconceptionPattern(
        topic="Foreign Key",
        name="foreign_key_unique_identifier",
        phrases=("unique identifier of its own row", "foreign key is the unique identifier"),
        reason="Confuses a foreign key with a primary key.",
    ),
    MisconceptionPattern(
        topic="Foreign Key",
        name="foreign_key_never_matches",
        phrases=("should never match any value", "never match another table"),
        reason="Contradicts that a foreign key references a value in another table.",
    ),
    MisconceptionPattern(
        topic="Database Table",
        name="row_confused_with_database",
        phrases=("row represents an entire database", "row is an entire database"),
        reason="Confuses one table row with a whole database.",
    ),
    MisconceptionPattern(
        topic="Embedding",
        name="embedding_original_text",
        phrases=("original text stored without any numeric form", "without any numeric form"),
        reason="Confuses embeddings with raw text storage.",
    ),
]


@dataclass(frozen=True)
class HybridEvaluationTrace:
    """Diagnostic trace for one hybrid evaluation."""

    result: EvaluationResult
    policy_name: str
    similarity: float
    semantic_similarity: float | None
    semantic_baseline_label: EvaluationLabel | None
    concept_coverage_ratio: float
    present_concepts: list[str]
    missing_concepts: list[str]
    misconception_detected: bool
    misconception_name: str | None
    misconception_reason: str | None
    misconception_matched_pattern: str | None
    final_decision_rule_fired: str
    decision_explanation: str


class HybridAnswerEvaluator(AnswerEvaluator):
    """Evaluate student answers with similarity plus diagnostic rules."""

    def __init__(
        self,
        key_concepts: str | Iterable[str] | Mapping[str, str | Iterable[str]] | None = None,
        similarity_evaluator: SimilarityAnswerEvaluator | None = None,
        semantic_similarity_evaluator: SimilarityAnswerEvaluator | None = None,
        misconception_detector: MisconceptionDetector | None = None,
        feedback_generator: FeedbackGenerator | None = None,
        policy: str = SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
        off_topic_threshold: float = 0.34,
        related_threshold: float = 0.45,
        correct_similarity_threshold: float = 0.75,
        correct_coverage_threshold: float = 0.66,
        misconception_confidence_threshold: float = 0.8,
    ) -> None:
        self.key_concepts = key_concepts
        self.similarity_evaluator = similarity_evaluator or SimilarityAnswerEvaluator(use_semantic_model=False)
        self.semantic_similarity_evaluator = semantic_similarity_evaluator
        self.misconception_detector = misconception_detector or MisconceptionDetector()
        self.feedback_generator = feedback_generator or FeedbackGenerator()
        if policy not in HYBRID_POLICIES:
            raise ValueError(f"Unknown hybrid evaluation policy: {policy}")
        self.policy = policy
        self.off_topic_threshold = off_topic_threshold
        self.related_threshold = related_threshold
        self.correct_similarity_threshold = correct_similarity_threshold
        self.correct_coverage_threshold = correct_coverage_threshold
        self.misconception_confidence_threshold = misconception_confidence_threshold

    def evaluate(self, input_data: AnswerEvaluationInput) -> EvaluationResult:
        """Evaluate an answer using hybrid diagnostic decision logic."""
        return self.evaluate_with_trace(input_data).result

    def evaluate_with_trace(self, input_data: AnswerEvaluationInput) -> HybridEvaluationTrace:
        """Evaluate an answer and return the result with diagnostic trace data."""
        similarity_result = self.similarity_evaluator.evaluate(input_data)
        similarity = similarity_result.similarity if similarity_result.similarity is not None else similarity_result.score
        semantic_result = self._semantic_result(input_data)
        semantic_similarity = (
            semantic_result.similarity if semantic_result and semantic_result.similarity is not None else None
        )
        semantic_label = semantic_result.label if semantic_result else None
        concepts = self._concepts_for_topic(input_data.topic)
        coverage = evaluate_concept_coverage(
            concepts,
            input_data.student_answer,
            self._extra_concept_aliases(),
        )
        misconception = self._detect_misconception(input_data.student_answer, input_data.topic)

        label, decision_rule, decision_explanation = self._decision_from_signals(
            similarity,
            semantic_similarity,
            semantic_label,
            coverage,
            misconception.misconception_detected,
            misconception.confidence,
        )
        confidence = self._confidence_for_label(label, similarity, coverage)
        diagnosis = self._diagnosis_for_label(label, coverage, misconception.reason)
        score = self._score_from_signals(label, similarity, coverage.coverage_ratio)
        feedback = self.feedback_generator.generate_feedback(
            label=label,
            score=score,
            missing_concepts=coverage.missing_concepts,
            misconception_detected=misconception.misconception_detected,
            learning_level=input_data.learning_level,
        )

        result = EvaluationResult(
            label=label,
            score=score,
            confidence=confidence,
            diagnosis=diagnosis,
            feedback=feedback,
            evaluator_type=EvaluatorType.HYBRID,
            similarity=similarity,
            missing_concepts=coverage.missing_concepts,
            misconception_detected=misconception.misconception_detected,
        )
        return HybridEvaluationTrace(
            result=result,
            policy_name=self.policy,
            similarity=similarity,
            semantic_similarity=semantic_similarity,
            semantic_baseline_label=semantic_label,
            concept_coverage_ratio=coverage.coverage_ratio,
            present_concepts=list(coverage.present_concepts),
            missing_concepts=list(coverage.missing_concepts),
            misconception_detected=misconception.misconception_detected,
            misconception_name=misconception.misconception_name,
            misconception_reason=misconception.reason,
            misconception_matched_pattern=misconception.matched_pattern,
            final_decision_rule_fired=decision_rule,
            decision_explanation=decision_explanation,
        )

    def _concepts_for_topic(self, topic: str | None) -> list[str]:
        if isinstance(self.key_concepts, Mapping):
            topic_key = topic or ""
            return split_concepts(
                self.key_concepts.get(topic_key)
                or self.key_concepts.get(topic_key.lower())
                or self.key_concepts.get(topic_key.title())
            )
        return split_concepts(self.key_concepts)

    def _semantic_result(self, input_data: AnswerEvaluationInput) -> EvaluationResult | None:
        if self.policy == CURRENT_HYBRID_POLICY:
            return None
        semantic_evaluator = self.semantic_similarity_evaluator
        if semantic_evaluator is None:
            return None
        if isinstance(semantic_evaluator, SimilarityAnswerEvaluator) and semantic_evaluator.use_semantic_model:
            semantic_similarity = semantic_evaluator._calculate_semantic_similarity(
                input_data.reference_answer,
                input_data.student_answer,
            )
            if semantic_similarity is None:
                return None
            label, confidence = semantic_evaluator._label_from_similarity(semantic_similarity)
            return semantic_evaluator._build_result(label, confidence, semantic_similarity)
        try:
            result = semantic_evaluator.evaluate(input_data)
        except Exception:
            return None
        if result.similarity is None:
            return None
        return result

    def _extra_concept_aliases(self) -> dict[str, list[str]] | None:
        if self.policy in {CONCEPT_ALIAS_EXPANSION_V2_POLICY, COMBINED_BOUNDARY_REFINEMENT_V2_POLICY}:
            return EXPERIMENTAL_CONCEPT_ALIASES
        return None

    def _detect_misconception(
        self,
        student_answer: str,
        topic: str | None,
    ):
        if self.policy in {
            MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
            COMBINED_BOUNDARY_REFINEMENT_V2_POLICY,
            OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
            OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
            OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
            OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
            OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
            CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
            SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
            MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
            CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
            CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
        }:
            patterns = [*self.misconception_detector.patterns, *EXPERIMENTAL_MISCONCEPTION_PATTERNS]
            return MisconceptionDetector(patterns).detect(student_answer, topic)
        return self.misconception_detector.detect(student_answer, topic)

    def _decision_from_signals(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        if self.policy == SEMANTIC_CORRECT_GUARD_POLICY:
            return self._semantic_correct_guard_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == CONSERVATIVE_MISSING_CONCEPT_POLICY:
            return self._conservative_missing_concept_decision(
                similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == SEMANTIC_OFFTOPIC_GUARD_POLICY:
            return self._semantic_offtopic_guard_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == MISCONCEPTION_FIRST_GUARDED_POLICY:
            return self._misconception_first_guarded_decision(
                similarity,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == COMBINED_SEMANTIC_HYBRID_POLICY:
            return self._combined_semantic_hybrid_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_BOUNDARY_RELAXED_POLICY:
            return self._off_topic_boundary_relaxed_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == MISSING_CONCEPT_CONSERVATIVE_V2_POLICY:
            return self._missing_concept_conservative_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == CONCEPT_ALIAS_EXPANSION_V2_POLICY:
            return self._combined_semantic_hybrid_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY:
            return self._combined_semantic_hybrid_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == COMBINED_BOUNDARY_REFINEMENT_V2_POLICY:
            return self._combined_boundary_refinement_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_STRICT_UNRELATED_V2_POLICY:
            return self._off_topic_strict_unrelated_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY:
            return self._off_topic_related_fallback_incorrect_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY:
            return self._off_topic_concept_overlap_guard_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY:
            return self._off_topic_semantic_margin_guard_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == OFF_TOPIC_COMBINED_GUARD_V2_POLICY:
            return self._off_topic_combined_guard_v2_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY:
            return self._correct_guard_then_offtopic_relaxation_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == SEMANTIC_CORRECT_MARGIN_GUARD_POLICY:
            return self._semantic_correct_margin_guard_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY:
            return self._missing_incorrect_boundary_guard_v1_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY:
            return self._concept_supported_correct_guard_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        if self.policy == CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY:
            return self._correct_preserving_offtopic_combined_decision(
                similarity,
                semantic_similarity,
                semantic_label,
                coverage,
                misconception_detected,
                misconception_confidence,
            )
        return self._current_hybrid_v2_decision(
            similarity,
            coverage,
            misconception_detected,
            misconception_confidence,
        )

    def _current_hybrid_v2_decision(
        self,
        similarity: float,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        # Decision priority:
        # 1. OFF_TOPIC: very weak similarity should not become a missing-concept diagnosis.
        # 2. strong CORRECT: protect high-similarity answers with strong concept coverage.
        # 3. strong MISCONCEPTION: diagnose clear known wrong mental models.
        # 4. MISSING_KEY_CONCEPT: related answers with some expected concept present but important gaps.
        # 5. PARTIALLY_CORRECT: some expected concept coverage without enough evidence for missing-key diagnosis.
        # 6. INCORRECT: fallback for weak or unsupported answers.
        if similarity < self.off_topic_threshold:
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                f"similarity {similarity:.4f} is below off-topic threshold {self.off_topic_threshold:.2f}",
            )
        if similarity >= self.correct_similarity_threshold and coverage.coverage_ratio >= self.correct_coverage_threshold:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                (
                    f"similarity {similarity:.4f} and coverage {coverage.coverage_ratio:.4f} "
                    "meet strong-correct thresholds"
                ),
            )
        if misconception_detected and misconception_confidence >= self.misconception_confidence_threshold:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"misconception pattern matched with confidence {misconception_confidence:.2f}",
            )
        if (
            coverage.present_concepts
            and coverage.missing_concepts
            and similarity >= self.related_threshold
        ):
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                (
                    f"answer is related with similarity {similarity:.4f}; "
                    f"present concepts: {', '.join(coverage.present_concepts)}; "
                    f"missing concepts: {', '.join(coverage.missing_concepts)}"
                ),
            )
        if coverage.present_concepts:
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                f"some expected concepts are present: {', '.join(coverage.present_concepts)}",
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            "answer is not off-topic but has no detected expected concepts or misconception pattern",
        )

    def _semantic_correct_guard_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label) and not high_confidence_misconception:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "semantic correct guard protected a high-confidence correct paraphrase",
            )
        return self._current_hybrid_v2_decision(
            similarity,
            coverage,
            misconception_detected,
            misconception_confidence,
        )

    def _conservative_missing_concept_decision(
        self,
        similarity: float,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        if similarity < self.off_topic_threshold:
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                f"similarity {similarity:.4f} is below off-topic threshold {self.off_topic_threshold:.2f}",
            )
        if similarity >= self.correct_similarity_threshold and coverage.coverage_ratio >= self.correct_coverage_threshold:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "strong similarity and concept coverage meet correct thresholds",
            )
        if misconception_detected and misconception_confidence >= self.misconception_confidence_threshold:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"misconception pattern matched with confidence {misconception_confidence:.2f}",
            )
        if (
            semantic_label != EvaluationLabel.CORRECT
            and coverage.present_concepts
            and coverage.missing_concepts
            and coverage.coverage_ratio >= 0.33
            and similarity >= self.related_threshold
        ):
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                (
                    "conservative missing-concept rule fired with meaningful but incomplete "
                    f"coverage {coverage.coverage_ratio:.4f}"
                ),
            )
        if coverage.present_concepts:
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                f"some expected concepts are present: {', '.join(coverage.present_concepts)}",
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            "answer is not off-topic but has no detected expected concepts or misconception pattern",
        )

    def _semantic_offtopic_guard_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if (
            not high_confidence_misconception
            and (
                (semantic_label == EvaluationLabel.OFF_TOPIC and coverage.coverage_ratio == 0.0)
                or (
                    semantic_similarity is not None
                    and semantic_similarity < 0.35
                    and similarity < self.related_threshold
                    and coverage.coverage_ratio == 0.0
                )
            )
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "semantic off-topic guard found very weak meaning and near-zero concept coverage",
            )
        return self._current_hybrid_v2_decision(
            similarity,
            coverage,
            misconception_detected,
            misconception_confidence,
        )

    def _misconception_first_guarded_decision(
        self,
        similarity: float,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        if similarity < self.off_topic_threshold and not misconception_detected:
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                f"similarity {similarity:.4f} is below off-topic threshold {self.off_topic_threshold:.2f}",
            )
        if misconception_detected and misconception_confidence >= self.misconception_confidence_threshold:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"guarded misconception-first rule matched with confidence {misconception_confidence:.2f}",
            )
        if similarity >= self.correct_similarity_threshold and coverage.coverage_ratio >= self.correct_coverage_threshold:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "strong similarity and concept coverage meet correct thresholds",
            )
        if coverage.present_concepts and coverage.missing_concepts and similarity >= self.related_threshold:
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                "answer is related with present and missing concepts",
            )
        if coverage.present_concepts:
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                f"some expected concepts are present: {', '.join(coverage.present_concepts)}",
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            "answer is not off-topic but has no detected expected concepts or misconception pattern",
        )

    def _combined_semantic_hybrid_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if (
            not high_confidence_misconception
            and (
                similarity < self.off_topic_threshold
                or (
                    semantic_label == EvaluationLabel.OFF_TOPIC
                    and coverage.coverage_ratio == 0.0
                    and similarity < self.related_threshold
                )
            )
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "combined policy found weak similarity and no strong diagnostic evidence",
            )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"combined policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "combined policy protected a semantic high-confidence correct answer",
            )
        if similarity >= self.correct_similarity_threshold and coverage.coverage_ratio >= self.correct_coverage_threshold:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "combined policy found strong similarity and concept coverage",
            )
        if (
            semantic_label != EvaluationLabel.CORRECT
            and coverage.present_concepts
            and coverage.missing_concepts
            and coverage.coverage_ratio >= 0.33
            and similarity >= self.related_threshold
        ):
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                "combined policy found related answer with meaningful incomplete concept coverage",
            )
        if coverage.present_concepts:
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                f"combined policy found some expected concepts: {', '.join(coverage.present_concepts)}",
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            "combined policy found no strong semantic, concept, or misconception evidence",
        )

    def _off_topic_boundary_relaxed_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        has_related_signal = (
            coverage.present_concepts
            or (semantic_similarity is not None and semantic_similarity >= 0.50)
            or semantic_label in {
                EvaluationLabel.CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.INCORRECT,
            }
        )
        if (
            not high_confidence_misconception
            and not has_related_signal
            and (
                similarity < 0.25
                or (
                    semantic_label == EvaluationLabel.OFF_TOPIC
                    and coverage.coverage_ratio == 0.0
                    and similarity < self.related_threshold
                )
            )
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "relaxed off-topic policy found no related semantic or concept signal",
            )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"relaxed policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "relaxed policy protected a semantic high-confidence correct answer",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "relaxed off-topic policy",
            missing_coverage_threshold=0.33,
        )

    def _missing_concept_conservative_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if (
            not high_confidence_misconception
            and (
                similarity < self.off_topic_threshold
                or (
                    semantic_label == EvaluationLabel.OFF_TOPIC
                    and coverage.coverage_ratio == 0.0
                    and similarity < self.related_threshold
                )
            )
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "conservative missing policy found weak similarity and no strong diagnostic evidence",
            )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"conservative missing policy kept misconception {misconception_confidence:.2f}",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "conservative missing policy protected semantic correct answer",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "conservative missing policy",
            missing_coverage_threshold=0.50,
        )

    def _combined_boundary_refinement_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        has_related_signal = (
            coverage.present_concepts
            or (semantic_similarity is not None and semantic_similarity >= 0.50)
            or semantic_label in {
                EvaluationLabel.CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.INCORRECT,
            }
        )
        if (
            not high_confidence_misconception
            and not has_related_signal
            and (
                similarity < 0.25
                or (
                    semantic_label == EvaluationLabel.OFF_TOPIC
                    and coverage.coverage_ratio == 0.0
                    and similarity < self.related_threshold
                )
            )
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "combined boundary v2 found no related semantic or concept signal",
            )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"combined boundary v2 kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "combined boundary v2 protected semantic high-confidence correct answer",
            )
        if similarity >= self.correct_similarity_threshold and coverage.coverage_ratio >= self.correct_coverage_threshold:
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "combined boundary v2 found strong similarity and concept coverage",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "combined boundary v2",
            missing_coverage_threshold=0.50,
        )

    def _missing_partial_incorrect_decision(
        self,
        similarity: float,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        policy_name: str,
        missing_coverage_threshold: float,
    ) -> tuple[EvaluationLabel, str, str]:
        if (
            semantic_label != EvaluationLabel.CORRECT
            and coverage.present_concepts
            and coverage.missing_concepts
            and coverage.coverage_ratio >= missing_coverage_threshold
            and similarity >= self.related_threshold
        ):
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                (
                    f"{policy_name} found meaningful incomplete concept coverage "
                    f"{coverage.coverage_ratio:.4f}"
                ),
            )
        if coverage.present_concepts:
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                f"{policy_name} found some expected concepts: {', '.join(coverage.present_concepts)}",
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            f"{policy_name} found no strong concept, misconception, or correct semantic signal",
        )

    def _off_topic_strict_unrelated_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"strict unrelated policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "strict unrelated policy found very low semantic similarity and no concept signal",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "strict unrelated policy protected semantic high-confidence correct answer",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "strict unrelated policy",
            missing_coverage_threshold=0.33,
        )

    def _off_topic_related_fallback_incorrect_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"related fallback policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "related fallback policy found a truly unrelated answer",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "related fallback policy protected semantic high-confidence correct answer",
            )
        if coverage.present_concepts:
            return self._missing_partial_incorrect_decision(
                similarity,
                semantic_label,
                coverage,
                "related fallback policy",
                missing_coverage_threshold=0.33,
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            "related fallback policy used INCORRECT for weak answer with some related semantic evidence",
        )

    def _off_topic_concept_overlap_guard_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"concept overlap guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if (
            not coverage.present_concepts
            and self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage)
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "concept overlap guard allowed OFF_TOPIC only with no concept coverage",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "concept overlap guard protected semantic high-confidence correct answer",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "concept overlap guard",
            missing_coverage_threshold=0.33,
        )

    def _off_topic_semantic_margin_guard_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"semantic margin guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if (
            semantic_similarity is not None
            and semantic_similarity < 0.30
            and semantic_label == EvaluationLabel.OFF_TOPIC
            and coverage.coverage_ratio == 0.0
            and similarity < self.related_threshold
        ):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "semantic margin guard found clear low semantic similarity",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "semantic margin guard protected semantic high-confidence correct answer",
            )
        if semantic_similarity is not None and 0.30 <= semantic_similarity < 0.55 and not coverage.present_concepts:
            return (
                EvaluationLabel.INCORRECT,
                EvaluationLabel.INCORRECT.value,
                "semantic margin guard used INCORRECT for borderline related answer",
            )
        return self._missing_partial_incorrect_decision(
            similarity,
            semantic_label,
            coverage,
            "semantic margin guard",
            missing_coverage_threshold=0.33,
        )

    def _off_topic_combined_guard_v2_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = (
            misconception_detected and misconception_confidence >= self.misconception_confidence_threshold
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"combined off-topic guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "combined off-topic guard found strict unrelatedness",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "combined off-topic guard protected semantic high-confidence correct answer",
            )
        if coverage.present_concepts:
            return self._missing_partial_incorrect_decision(
                similarity,
                semantic_label,
                coverage,
                "combined off-topic guard",
                missing_coverage_threshold=0.33,
            )
        if semantic_similarity is not None and semantic_similarity >= 0.30:
            return (
                EvaluationLabel.INCORRECT,
                EvaluationLabel.INCORRECT.value,
                "combined off-topic guard used INCORRECT for weak but semantically related answer",
            )
        return (
            EvaluationLabel.OFF_TOPIC,
            EvaluationLabel.OFF_TOPIC.value,
            "combined off-topic guard found no semantic or concept evidence",
        )

    def _correct_guard_then_offtopic_relaxation_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = self._high_confidence_misconception(
            misconception_detected,
            misconception_confidence,
        )
        if self._high_confidence_correct_signal(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "correct guard protected strong semantic or concept-supported correct evidence",
            )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"correct guard policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        return self._off_topic_related_fallback_after_guards(
            similarity,
            semantic_similarity,
            semantic_label,
            coverage,
            "correct guard policy",
        )

    def _semantic_correct_margin_guard_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = self._high_confidence_misconception(
            misconception_detected,
            misconception_confidence,
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"semantic correct margin guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if (
            semantic_similarity is not None
            and semantic_similarity >= 0.78
            and semantic_label in {EvaluationLabel.CORRECT, EvaluationLabel.PARTIALLY_CORRECT}
            and (coverage.coverage_ratio >= 0.33 or similarity >= self.related_threshold)
        ):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "semantic correct margin guard protected high semantic correct evidence",
            )
        if self._strong_lexical_concept_correct(similarity, coverage):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "semantic correct margin guard kept strong lexical and concept coverage",
            )
        return self._off_topic_related_fallback_after_guards(
            similarity,
            semantic_similarity,
            semantic_label,
            coverage,
            "semantic correct margin guard",
        )

    def _missing_incorrect_boundary_guard_v1_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = self._high_confidence_misconception(
            misconception_detected,
            misconception_confidence,
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"missing-incorrect boundary guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if (
            semantic_similarity is not None
            and semantic_similarity >= 0.78
            and semantic_label in {EvaluationLabel.CORRECT, EvaluationLabel.PARTIALLY_CORRECT}
            and (coverage.coverage_ratio >= 0.33 or similarity >= self.related_threshold)
        ):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "missing-incorrect boundary guard protected high semantic correct evidence",
            )
        if self._strong_lexical_concept_correct(similarity, coverage):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "missing-incorrect boundary guard kept strong lexical and concept coverage",
            )
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "missing-incorrect boundary guard found strict unrelatedness",
            )
        if (
            semantic_similarity is not None
            and semantic_similarity >= 0.55
            and semantic_label != EvaluationLabel.CORRECT
            and coverage.present_concepts
            and coverage.missing_concepts
            and 0.0 < coverage.coverage_ratio <= 0.50
        ):
            return (
                EvaluationLabel.MISSING_KEY_CONCEPT,
                EvaluationLabel.MISSING_KEY_CONCEPT.value,
                (
                    "missing-incorrect boundary guard kept related partial concept "
                    f"coverage {coverage.coverage_ratio:.4f} as missing-key-concept"
                ),
            )
        return self._off_topic_related_fallback_after_guards(
            similarity,
            semantic_similarity,
            semantic_label,
            coverage,
            "missing-incorrect boundary guard",
        )

    def _concept_supported_correct_guard_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = self._high_confidence_misconception(
            misconception_detected,
            misconception_confidence,
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"concept-supported correct guard kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._semantic_predicts_correct(semantic_similarity, semantic_label):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "concept-supported correct guard protected semantic correct answer",
            )
        if self._strong_lexical_concept_correct(similarity, coverage) or (
            semantic_similarity is not None
            and semantic_similarity >= 0.76
            and coverage.coverage_ratio >= 0.50
        ):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "concept-supported correct guard found strong overlap and semantic support",
            )
        if (
            coverage.present_concepts
            and semantic_similarity is not None
            and semantic_similarity >= 0.50
            and similarity < self.off_topic_threshold
        ):
            return (
                EvaluationLabel.PARTIALLY_CORRECT,
                EvaluationLabel.PARTIALLY_CORRECT.value,
                "concept-supported correct guard kept related concept evidence out of OFF_TOPIC",
            )
        return self._off_topic_related_fallback_after_guards(
            similarity,
            semantic_similarity,
            semantic_label,
            coverage,
            "concept-supported correct guard",
        )

    def _correct_preserving_offtopic_combined_decision(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> tuple[EvaluationLabel, str, str]:
        high_confidence_misconception = self._high_confidence_misconception(
            misconception_detected,
            misconception_confidence,
        )
        if high_confidence_misconception:
            return (
                EvaluationLabel.MISCONCEPTION,
                EvaluationLabel.MISCONCEPTION.value,
                f"correct-preserving combined policy kept high-confidence misconception {misconception_confidence:.2f}",
            )
        if self._high_confidence_correct_signal(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.CORRECT,
                EvaluationLabel.CORRECT.value,
                "correct-preserving combined policy protected strong correct evidence",
            )
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                "correct-preserving combined policy found strict unrelatedness",
            )
        if coverage.present_concepts:
            return self._missing_partial_incorrect_decision(
                similarity,
                semantic_label,
                coverage,
                "correct-preserving combined policy",
                missing_coverage_threshold=0.33,
            )
        if semantic_similarity is not None and semantic_similarity >= 0.30:
            return (
                EvaluationLabel.INCORRECT,
                EvaluationLabel.INCORRECT.value,
                "correct-preserving combined policy used INCORRECT for weak but related semantic evidence",
            )
        return (
            EvaluationLabel.OFF_TOPIC,
            EvaluationLabel.OFF_TOPIC.value,
            "correct-preserving combined policy found no semantic or concept evidence",
        )

    def _off_topic_related_fallback_after_guards(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
        policy_name: str,
    ) -> tuple[EvaluationLabel, str, str]:
        if self._strictly_unrelated(similarity, semantic_similarity, semantic_label, coverage):
            return (
                EvaluationLabel.OFF_TOPIC,
                EvaluationLabel.OFF_TOPIC.value,
                f"{policy_name} found strict unrelatedness",
            )
        if coverage.present_concepts:
            return self._missing_partial_incorrect_decision(
                similarity,
                semantic_label,
                coverage,
                policy_name,
                missing_coverage_threshold=0.33,
            )
        return (
            EvaluationLabel.INCORRECT,
            EvaluationLabel.INCORRECT.value,
            f"{policy_name} used INCORRECT for weak but related answer evidence",
        )

    def _high_confidence_misconception(
        self,
        misconception_detected: bool,
        misconception_confidence: float,
    ) -> bool:
        return misconception_detected and misconception_confidence >= self.misconception_confidence_threshold

    def _strong_lexical_concept_correct(
        self,
        similarity: float,
        coverage: ConceptCoverageResult,
    ) -> bool:
        return similarity >= self.correct_similarity_threshold and (
            coverage.coverage_ratio >= self.correct_coverage_threshold
            or not coverage.missing_concepts
        )

    def _high_confidence_correct_signal(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
    ) -> bool:
        return (
            self._semantic_predicts_correct(semantic_similarity, semantic_label)
            or self._strong_lexical_concept_correct(
                similarity,
                coverage,
            )
            or (
                semantic_similarity is not None
                and semantic_similarity >= 0.80
                and semantic_label in {EvaluationLabel.CORRECT, EvaluationLabel.PARTIALLY_CORRECT}
                and (coverage.present_concepts or similarity >= self.related_threshold)
            )
        )

    def _strictly_unrelated(
        self,
        similarity: float,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
        coverage: ConceptCoverageResult,
    ) -> bool:
        if coverage.coverage_ratio > 0.0:
            return False
        if semantic_similarity is None and semantic_label is None:
            return similarity < 0.25
        if semantic_label != EvaluationLabel.OFF_TOPIC:
            return False
        if semantic_similarity is None:
            return similarity < 0.25
        return semantic_similarity < 0.30 and similarity < self.related_threshold

    def _semantic_predicts_correct(
        self,
        semantic_similarity: float | None,
        semantic_label: EvaluationLabel | None,
    ) -> bool:
        return semantic_label == EvaluationLabel.CORRECT or (
            semantic_similarity is not None and semantic_similarity >= 0.85
        )

    def _confidence_for_label(
        self,
        label: EvaluationLabel,
        similarity: float,
        coverage: ConceptCoverageResult,
    ) -> ConfidenceLevel:
        if label in {EvaluationLabel.OFF_TOPIC, EvaluationLabel.MISCONCEPTION}:
            return ConfidenceLevel.HIGH
        if label == EvaluationLabel.CORRECT and similarity >= 0.85 and coverage.coverage_ratio == 1.0:
            return ConfidenceLevel.HIGH
        if label == EvaluationLabel.MISSING_KEY_CONCEPT and coverage.present_concepts:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.MEDIUM

    def _score_from_signals(
        self,
        label: EvaluationLabel,
        similarity: float,
        coverage_ratio: float,
    ) -> float:
        combined_score = (similarity * 0.6) + (coverage_ratio * 0.4)
        if label == EvaluationLabel.MISCONCEPTION:
            combined_score = min(combined_score, 0.45)
        if label == EvaluationLabel.OFF_TOPIC:
            combined_score = min(similarity, 0.2)
        return round(max(0.0, min(1.0, combined_score)), 4)

    def _diagnosis_for_label(
        self,
        label: EvaluationLabel,
        coverage: ConceptCoverageResult,
        misconception_reason: str | None,
    ) -> str:
        if label == EvaluationLabel.OFF_TOPIC:
            return "The answer appears unrelated to the reference answer."
        if label == EvaluationLabel.MISCONCEPTION:
            return misconception_reason or "The answer matches a known misconception pattern."
        if label == EvaluationLabel.MISSING_KEY_CONCEPT:
            missing = ", ".join(coverage.missing_concepts)
            return f"The answer is related but misses required concepts: {missing}."
        if label == EvaluationLabel.CORRECT:
            return "The answer is similar to the reference and covers the key concepts."
        if label == EvaluationLabel.PARTIALLY_CORRECT:
            return "The answer includes some key concepts but is incomplete."
        return "The answer does not match the expected idea well."
