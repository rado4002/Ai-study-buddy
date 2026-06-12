from services.answer_evaluation.hybrid_evaluator import (
    CONSERVATIVE_MISSING_CONCEPT_POLICY,
    CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
    CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
    CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    CURRENT_HYBRID_POLICY,
    HYBRID_POLICIES,
    MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    MISCONCEPTION_FIRST_GUARDED_POLICY,
    MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
    OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
    OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
    OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
    SEMANTIC_CORRECT_GUARD_POLICY,
    SEMANTIC_OFFTOPIC_GUARD_POLICY,
    HybridAnswerEvaluator,
)
from services.answer_evaluation.concept_coverage import evaluate_concept_coverage
from services.answer_evaluation.models import (
    AnswerEvaluationInput,
    ConfidenceLevel,
    EvaluationLabel,
    EvaluationResult,
    EvaluatorType,
)


class FixedSimilarityEvaluator:
    def __init__(
        self,
        similarity: float,
        label: EvaluationLabel = EvaluationLabel.INCORRECT,
    ) -> None:
        self.similarity = similarity
        self.label = label

    def evaluate(self, input_data):
        return EvaluationResult(
            label=self.label,
            score=self.similarity,
            confidence=ConfidenceLevel.MEDIUM,
            diagnosis="fixed",
            feedback="fixed",
            evaluator_type=EvaluatorType.BASELINE_SIMILARITY,
            similarity=self.similarity,
        )


def _input(
    student_answer: str,
    topic: str = "Stack",
    reference_answer: str = "A stack uses last-in first-out order.",
) -> AnswerEvaluationInput:
    return AnswerEvaluationInput(
        question="Test question?",
        reference_answer=reference_answer,
        student_answer=student_answer,
        topic=topic,
        learning_level="university_cs",
    )


def test_hybrid_evaluator_returns_correct():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.9),
    )

    result = evaluator.evaluate(_input("A stack follows last in first out order."))

    assert result.label == EvaluationLabel.CORRECT
    assert result.evaluator_type == EvaluatorType.HYBRID
    assert result.missing_concepts == []


def test_hybrid_evaluator_returns_partially_correct():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["remove"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
    )

    result = evaluator.evaluate(_input("It removes an item."))

    assert result.label == EvaluationLabel.PARTIALLY_CORRECT
    assert result.misconception_detected is False


def test_hybrid_evaluator_returns_missing_key_concept():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["middle item", "sorted input", "halve search space"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
    )

    result = evaluator.evaluate(
        _input(
            "It checks the middle item.",
            topic="Binary Search",
            reference_answer="Binary search needs sorted input because it halves the search space.",
        )
    )

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT
    assert result.missing_concepts == ["sorted input", "halve search space"]
    assert "sorted input" in result.feedback


def test_off_topic_answer_is_not_labeled_missing_key_concept():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples", "target output"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning uses labeled examples with target outputs.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC
    assert result.label != EvaluationLabel.MISSING_KEY_CONCEPT


def test_correct_paraphrase_is_not_mislabeled_missing_key_concept():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO", "pop", "newest first"],
        similarity_evaluator=FixedSimilarityEvaluator(0.86),
    )

    result = evaluator.evaluate(_input("A stack follows last in first out order and pop removes the newest item."))

    assert result.label == EvaluationLabel.CORRECT
    assert result.label != EvaluationLabel.MISSING_KEY_CONCEPT


def test_hybrid_evaluator_returns_misconception_before_missing_concept():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
    )

    result = evaluator.evaluate(_input("A stack removes the oldest item first."))

    assert result.label == EvaluationLabel.MISCONCEPTION
    assert result.misconception_detected is True
    assert result.missing_concepts == ["LIFO"]


def test_weak_unrelated_answer_becomes_off_topic_or_incorrect():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["unique identifier", "row"],
        similarity_evaluator=FixedSimilarityEvaluator(0.3),
    )

    result = evaluator.evaluate(
        _input(
            "It makes the database use less electricity.",
            topic="Primary Key",
            reference_answer="A primary key uniquely identifies each row.",
        )
    )

    assert result.label in {EvaluationLabel.OFF_TOPIC, EvaluationLabel.INCORRECT}
    assert result.label != EvaluationLabel.MISSING_KEY_CONCEPT


def test_hybrid_evaluator_returns_incorrect():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["unique identifier"],
        similarity_evaluator=FixedSimilarityEvaluator(0.36),
    )

    result = evaluator.evaluate(
        _input(
            "It encrypts the database.",
            topic="Primary Key",
            reference_answer="A primary key uniquely identifies each table row.",
        )
    )

    assert result.label == EvaluationLabel.INCORRECT


def test_hybrid_evaluator_returns_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning trains a model with labeled examples.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC


def test_hybrid_evaluator_accepts_topic_key_concepts_mapping():
    evaluator = HybridAnswerEvaluator(
        key_concepts={"Queue": "FIFO; front"},
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
    )

    result = evaluator.evaluate(
        _input(
            "A queue uses first in first out order.",
            topic="Queue",
            reference_answer="A queue removes the front item first.",
        )
    )

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT
    assert result.missing_concepts == ["front"]


def test_hybrid_trace_returns_decision_rule_and_diagnostics():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.9),
        policy=CURRENT_HYBRID_POLICY,
    )

    trace = evaluator.evaluate_with_trace(_input("A stack follows last in first out order."))

    assert trace.result.label == EvaluationLabel.CORRECT
    assert trace.final_decision_rule_fired == "CORRECT"
    assert trace.policy_name == CURRENT_HYBRID_POLICY
    assert trace.decision_explanation
    assert trace.similarity == 0.9
    assert trace.concept_coverage_ratio == 1.0
    assert trace.present_concepts == ["LIFO"]


def test_new_recursion_memory_misconception_pattern_is_detected():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["base case"],
        similarity_evaluator=FixedSimilarityEvaluator(0.5),
    )

    trace = evaluator.evaluate_with_trace(
        _input(
            "Recursion stops when the computer memory becomes full.",
            topic="Recursion",
            reference_answer="A base case stops recursion.",
        )
    )

    assert trace.result.label == EvaluationLabel.MISCONCEPTION
    assert trace.misconception_detected is True
    assert trace.misconception_name == "recursion_stops_by_memory"


def test_all_hybrid_policies_return_evaluation_result():
    for policy in HYBRID_POLICIES:
        evaluator = HybridAnswerEvaluator(
            key_concepts=["LIFO"],
            similarity_evaluator=FixedSimilarityEvaluator(0.7),
            semantic_similarity_evaluator=FixedSimilarityEvaluator(0.7),
            policy=policy,
        )

        result = evaluator.evaluate(_input("A stack follows last in first out order."))

        assert isinstance(result, EvaluationResult)
        assert result.evaluator_type == EvaluatorType.HYBRID


def test_evaluate_remains_backward_compatible():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.9),
    )

    result = evaluator.evaluate(_input("A stack follows last in first out order."))

    assert isinstance(result, EvaluationResult)
    assert evaluator.policy == SEMANTIC_CORRECT_MARGIN_GUARD_POLICY


def test_trace_includes_policy_and_semantic_arbitration_fields():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.9, EvaluationLabel.CORRECT),
        policy=SEMANTIC_CORRECT_GUARD_POLICY,
    )

    trace = evaluator.evaluate_with_trace(_input("A stack removes the most recent item first."))

    assert trace.policy_name == SEMANTIC_CORRECT_GUARD_POLICY
    assert trace.semantic_similarity == 0.9
    assert trace.semantic_baseline_label == EvaluationLabel.CORRECT
    assert trace.final_decision_rule_fired


def test_semantic_correct_guard_protects_correct_paraphrase():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO", "pop", "top"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.9, EvaluationLabel.CORRECT),
        policy=SEMANTIC_CORRECT_GUARD_POLICY,
    )

    result = evaluator.evaluate(_input("A stack removes the most recent item first."))

    assert result.label == EvaluationLabel.CORRECT
    assert result.label != EvaluationLabel.MISSING_KEY_CONCEPT


def test_conservative_missing_concept_still_detects_related_incomplete_answer():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["middle item", "sorted input", "halve search space"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.6, EvaluationLabel.INCORRECT),
        policy=CONSERVATIVE_MISSING_CONCEPT_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It checks the middle item.",
            topic="Binary Search",
            reference_answer="Binary search needs sorted input because it halves the search space.",
        )
    )

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT


def test_misconception_first_guarded_detects_stack_fifo_and_queue_lifo():
    stack_evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.9, EvaluationLabel.CORRECT),
        policy=MISCONCEPTION_FIRST_GUARDED_POLICY,
    )
    queue_evaluator = HybridAnswerEvaluator(
        key_concepts=["FIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.9, EvaluationLabel.CORRECT),
        policy=MISCONCEPTION_FIRST_GUARDED_POLICY,
    )

    stack_result = stack_evaluator.evaluate(_input("A stack works first in first out.", topic="Stack"))
    queue_result = queue_evaluator.evaluate(
        _input(
            "A queue removes the newest item first.",
            topic="Queue",
            reference_answer="A queue follows first-in first-out order.",
        )
    )

    assert stack_result.label == EvaluationLabel.MISCONCEPTION
    assert queue_result.label == EvaluationLabel.MISCONCEPTION


def test_semantic_offtopic_guard_keeps_unrelated_answer_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples", "target output"],
        similarity_evaluator=FixedSimilarityEvaluator(0.5),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=SEMANTIC_OFFTOPIC_GUARD_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning uses labeled examples with target outputs.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC


def test_off_topic_boundary_relaxed_keeps_related_weak_answer_from_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["FIFO", "dequeue"],
        similarity_evaluator=FixedSimilarityEvaluator(0.28),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.56, EvaluationLabel.INCORRECT),
        policy=OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "A queue removes items in order.",
            topic="Queue",
            reference_answer="A queue follows first-in first-out order.",
        )
    )

    assert result.label != EvaluationLabel.OFF_TOPIC


def test_off_topic_boundary_relaxed_keeps_truly_unrelated_answer_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=OFF_TOPIC_BOUNDARY_RELAXED_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning uses labeled examples.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC


def test_concept_alias_expansion_improves_coverage_without_broad_false_match():
    with_aliases = HybridAnswerEvaluator(
        key_concepts=["vertices"],
        similarity_evaluator=FixedSimilarityEvaluator(0.6),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.6, EvaluationLabel.INCORRECT),
        policy=CONCEPT_ALIAS_EXPANSION_V2_POLICY,
    )
    without_aliases = evaluate_concept_coverage(["vertices"], "A graph has nodes.")

    trace = with_aliases.evaluate_with_trace(
        _input(
            "A graph has nodes.",
            topic="Graph",
            reference_answer="A graph has vertices and edges.",
        )
    )
    broad_false_match = evaluate_concept_coverage(["vertices"], "A graph has data.")

    assert without_aliases.coverage_ratio == 0.0
    assert trace.concept_coverage_ratio == 1.0
    assert broad_false_match.coverage_ratio == 0.0


def test_misconception_pattern_expansion_detects_tree_cycle_pattern():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["root", "child nodes"],
        similarity_evaluator=FixedSimilarityEvaluator(0.5),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.5, EvaluationLabel.INCORRECT),
        policy=MISCONCEPTION_PATTERN_EXPANSION_V2_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "A tree is a circular structure where every node points back to itself.",
            topic="Tree",
            reference_answer="A tree is a hierarchy with a root and child nodes.",
        )
    )

    assert result.label == EvaluationLabel.MISCONCEPTION


def test_offtopic_candidate_policies_return_evaluation_result():
    policies = [
        OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
        OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
        OFF_TOPIC_CONCEPT_OVERLAP_GUARD_V2_POLICY,
        OFF_TOPIC_SEMANTIC_MARGIN_GUARD_V2_POLICY,
        OFF_TOPIC_COMBINED_GUARD_V2_POLICY,
    ]
    for policy in policies:
        evaluator = HybridAnswerEvaluator(
            key_concepts=["FIFO"],
            similarity_evaluator=FixedSimilarityEvaluator(0.4),
            semantic_similarity_evaluator=FixedSimilarityEvaluator(0.5, EvaluationLabel.INCORRECT),
            policy=policy,
        )

        result = evaluator.evaluate(
            _input(
                "A queue removes items in order.",
                topic="Queue",
                reference_answer="A queue follows first-in first-out order.",
            )
        )

        assert isinstance(result, EvaluationResult)


def test_related_fallback_policy_uses_incorrect_for_weak_related_answer():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["dequeue", "front"],
        similarity_evaluator=FixedSimilarityEvaluator(0.28),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.52, EvaluationLabel.INCORRECT),
        policy=OFF_TOPIC_RELATED_FALLBACK_INCORRECT_V2_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It changes the queue by making it shorter.",
            topic="Queue",
            reference_answer="Dequeue removes the front item from a queue.",
        )
    )

    assert result.label == EvaluationLabel.INCORRECT


def test_strict_unrelated_policy_keeps_truly_unrelated_answer_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning uses labeled examples.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC


def test_offtopic_candidate_keeps_high_confidence_misconception():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["FIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=OFF_TOPIC_STRICT_UNRELATED_V2_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "A queue removes the newest item first.",
            topic="Queue",
            reference_answer="A queue uses first-in first-out order.",
        )
    )

    assert result.label == EvaluationLabel.MISCONCEPTION


def test_current_default_promoted_to_semantic_correct_margin_guard_after_revalidation():
    evaluator = HybridAnswerEvaluator()

    assert evaluator.policy == SEMANTIC_CORRECT_MARGIN_GUARD_POLICY


def test_correct_preserving_offtopic_policies_return_evaluation_result():
    policies = [
        CORRECT_GUARD_THEN_OFFTOPIC_RELAXATION_POLICY,
        SEMANTIC_CORRECT_MARGIN_GUARD_POLICY,
        CONCEPT_SUPPORTED_CORRECT_GUARD_POLICY,
        CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    ]
    for policy in policies:
        evaluator = HybridAnswerEvaluator(
            key_concepts=["LIFO"],
            similarity_evaluator=FixedSimilarityEvaluator(0.7),
            semantic_similarity_evaluator=FixedSimilarityEvaluator(0.7, EvaluationLabel.PARTIALLY_CORRECT),
            policy=policy,
        )

        result = evaluator.evaluate(_input("A stack follows last in first out order."))

        assert isinstance(result, EvaluationResult)


def test_correct_preserving_policy_protects_correct_paraphrase():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO", "newest first", "pop"],
        similarity_evaluator=FixedSimilarityEvaluator(0.82),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.84, EvaluationLabel.PARTIALLY_CORRECT),
        policy=CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    )

    result = evaluator.evaluate(_input("A stack removes the most recently added item first."))

    assert result.label == EvaluationLabel.CORRECT


def test_correct_preserving_policy_keeps_truly_unrelated_answer_off_topic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["labeled examples"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "Rainbows appear when light bends through water drops.",
            topic="Supervised Learning",
            reference_answer="Supervised learning uses labeled examples.",
        )
    )

    assert result.label == EvaluationLabel.OFF_TOPIC


def test_correct_preserving_policy_sends_weak_related_answer_to_incorrect_not_offtopic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["dequeue", "front"],
        similarity_evaluator=FixedSimilarityEvaluator(0.28),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.52, EvaluationLabel.INCORRECT),
        policy=CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It changes the queue by making it shorter.",
            topic="Queue",
            reference_answer="Dequeue removes the front item from a queue.",
        )
    )

    assert result.label == EvaluationLabel.INCORRECT


def test_correct_preserving_policy_keeps_high_confidence_misconception():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["FIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.1),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=CORRECT_PRESERVING_OFFTOPIC_COMBINED_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "A queue removes the newest item first.",
            topic="Queue",
            reference_answer="A queue uses first-in first-out order.",
        )
    )

    assert result.label == EvaluationLabel.MISCONCEPTION


def test_missing_incorrect_boundary_candidate_returns_evaluation_result():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["middle item", "sorted input", "halve search space"],
        similarity_evaluator=FixedSimilarityEvaluator(0.4),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.6, EvaluationLabel.INCORRECT),
        policy=MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It checks the middle item.",
            topic="Binary Search",
            reference_answer="Binary search needs sorted input and halves the search space.",
        )
    )

    assert isinstance(result, EvaluationResult)


def test_missing_incorrect_boundary_candidate_keeps_related_incomplete_answer_missing():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["middle item", "sorted input", "halve search space"],
        similarity_evaluator=FixedSimilarityEvaluator(0.3),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.6, EvaluationLabel.INCORRECT),
        policy=MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It checks the middle item.",
            topic="Binary Search",
            reference_answer="Binary search needs sorted input and halves the search space.",
        )
    )

    assert result.label == EvaluationLabel.MISSING_KEY_CONCEPT


def test_missing_incorrect_boundary_candidate_keeps_wrong_answer_incorrect_or_offtopic():
    evaluator = HybridAnswerEvaluator(
        key_concepts=["middle item", "sorted input", "halve search space"],
        similarity_evaluator=FixedSimilarityEvaluator(0.2),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.4, EvaluationLabel.INCORRECT),
        policy=MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    )

    result = evaluator.evaluate(
        _input(
            "It changes the screen brightness.",
            topic="Binary Search",
            reference_answer="Binary search needs sorted input and halves the search space.",
        )
    )

    assert result.label in {EvaluationLabel.INCORRECT, EvaluationLabel.OFF_TOPIC}
    assert result.label != EvaluationLabel.MISSING_KEY_CONCEPT


def test_missing_incorrect_boundary_candidate_preserves_misconception_and_correct():
    misconception_evaluator = HybridAnswerEvaluator(
        key_concepts=["FIFO"],
        similarity_evaluator=FixedSimilarityEvaluator(0.2),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.2, EvaluationLabel.OFF_TOPIC),
        policy=MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    )
    correct_evaluator = HybridAnswerEvaluator(
        key_concepts=["LIFO", "newest first", "pop"],
        similarity_evaluator=FixedSimilarityEvaluator(0.82),
        semantic_similarity_evaluator=FixedSimilarityEvaluator(0.84, EvaluationLabel.PARTIALLY_CORRECT),
        policy=MISSING_INCORRECT_BOUNDARY_GUARD_V1_POLICY,
    )

    misconception = misconception_evaluator.evaluate(
        _input(
            "A queue removes the newest item first.",
            topic="Queue",
            reference_answer="A queue uses first-in first-out order.",
        )
    )
    correct = correct_evaluator.evaluate(_input("A stack removes the most recently added item first."))

    assert misconception.label == EvaluationLabel.MISCONCEPTION
    assert correct.label == EvaluationLabel.CORRECT
