# OFF_TOPIC Boundary Experiment

## Purpose

Step 23 tested narrow `OFF_TOPIC` boundary refinements on top of the current best hybrid evaluator.

The goal was to reduce false `OFF_TOPIC` predictions for related incomplete answers without damaging the current strengths:

- high `MISCONCEPTION` performance
- protected `CORRECT` performance
- non-zero `MISSING_KEY_CONCEPT` performance
- overall accuracy above the semantic baseline

No UI, quiz, correction, prompts, LLM, RAG, database, dataset rows, training, lexical baseline, semantic baseline, or user-facing workflow changed.

## Current Best Policy Before Step 23

Default policy before the experiment:

```text
misconception_pattern_expansion_v2
```

Current baseline:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.504
```

Current hybrid F1:

```text
CORRECT: 0.533
PARTIALLY_CORRECT: 0.214
MISSING_KEY_CONCEPT: 0.111
MISCONCEPTION: 0.947
INCORRECT: 0.432
OFF_TOPIC: 0.625
```

## Candidate Policies Tested

```text
current_best_control
off_topic_strict_unrelated_v2
off_topic_related_fallback_incorrect_v2
off_topic_concept_overlap_guard_v2
off_topic_semantic_margin_guard_v2
off_topic_combined_guard_v2
```

Candidate intent:

- `current_best_control`: existing `misconception_pattern_expansion_v2` default.
- `off_topic_strict_unrelated_v2`: require stricter unrelatedness before `OFF_TOPIC`.
- `off_topic_related_fallback_incorrect_v2`: send weak-but-related answers to `INCORRECT` instead of `OFF_TOPIC`.
- `off_topic_concept_overlap_guard_v2`: block `OFF_TOPIC` when expected concept coverage is present.
- `off_topic_semantic_margin_guard_v2`: treat borderline semantic similarity as `INCORRECT`, not `OFF_TOPIC`.
- `off_topic_combined_guard_v2`: combine strict unrelatedness, concept overlap, semantic margin, and weak-related fallback.

## Comparison Table

```text
candidate,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_precision,OFF_TOPIC_recall,OFF_TOPIC_F1
current_best_control,0.504,0.533,0.214,0.111,0.947,0.432,0.455,1.000,0.625
off_topic_strict_unrelated_v2,0.521,0.483,0.267,0.108,0.947,0.387,0.755,1.000,0.860
off_topic_related_fallback_incorrect_v2,0.521,0.483,0.267,0.108,0.947,0.387,0.755,1.000,0.860
off_topic_concept_overlap_guard_v2,0.521,0.483,0.267,0.108,0.947,0.387,0.755,1.000,0.860
off_topic_semantic_margin_guard_v2,0.521,0.483,0.267,0.108,0.947,0.387,0.755,1.000,0.860
off_topic_combined_guard_v2,0.517,0.483,0.267,0.108,0.947,0.373,0.741,1.000,0.851
```

Focused `OFF_TOPIC` counts:

```text
candidate,total_errors,false_OFF_TOPIC,MISSING_KEY_CONCEPT_to_OFF_TOPIC,PARTIALLY_CORRECT_to_OFF_TOPIC,CORRECT_to_OFF_TOPIC,MISCONCEPTION_to_OFF_TOPIC
current_best_control,119,48,21,14,2,1
off_topic_strict_unrelated_v2,115,13,4,3,0,0
off_topic_related_fallback_incorrect_v2,115,13,4,3,0,0
off_topic_concept_overlap_guard_v2,115,13,4,3,0,0
off_topic_semantic_margin_guard_v2,115,13,4,3,0,0
off_topic_combined_guard_v2,116,14,4,3,0,0
```

CSV outputs:

```text
training/answer_evaluation/analysis/offtopic_boundary_policy_comparison.csv
training/answer_evaluation/analysis/offtopic_boundary_error_summary.csv
```

## Objective Acceptance Gates

Hard gates:

```text
accuracy must stay >= 0.504, or improve another target clearly without dropping below 0.500
MISCONCEPTION F1 must stay >= 0.90
CORRECT F1 must stay >= 0.50
MISSING_KEY_CONCEPT F1 must stay > 0.000
OFF_TOPIC recall must not collapse
total errors must not increase
```

Gate result:

| Candidate | Gate result | Reason |
|---|---|---|
| current_best_control | Pass | Existing default remains valid. |
| off_topic_strict_unrelated_v2 | Fail | `CORRECT` F1 dropped to `0.483`, below the `0.50` gate. |
| off_topic_related_fallback_incorrect_v2 | Fail | `CORRECT` F1 dropped to `0.483`, below the `0.50` gate. |
| off_topic_concept_overlap_guard_v2 | Fail | `CORRECT` F1 dropped to `0.483`, below the `0.50` gate. |
| off_topic_semantic_margin_guard_v2 | Fail | `CORRECT` F1 dropped to `0.483`, below the `0.50` gate. |
| off_topic_combined_guard_v2 | Fail | `CORRECT` F1 dropped to `0.483`, below the `0.50` gate. |

## Winning Candidate

No new candidate was promoted.

Reason:

The OFF_TOPIC candidates did reduce false `OFF_TOPIC` errors strongly, but every candidate also reduced `CORRECT` F1 below the hard gate:

```text
CORRECT F1: 0.533 -> 0.483
```

The objective rule was to choose the best balanced candidate, not a candidate with one isolated boundary improvement. Because all candidates failed the `CORRECT` F1 gate, the default remains:

```text
misconception_pattern_expansion_v2
```

## Before And After Metrics

Because no candidate passed all gates, the default did not change.

Before Step 23:

```text
Hybrid accuracy: 0.504
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.214
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.947
INCORRECT F1: 0.432
OFF_TOPIC F1: 0.625
```

After Step 23:

```text
Hybrid accuracy: 0.504
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.214
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.947
INCORRECT F1: 0.432
OFF_TOPIC F1: 0.625
```

## OFF_TOPIC Boundary Counts

Because no candidate was promoted, production-default counts remain unchanged:

```text
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21 -> 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14 -> 14
false OFF_TOPIC related answers: 48 -> 48
true OFF_TOPIC recall: 1.000 -> 1.000
```

Best candidate tradeoff observed:

```text
false OFF_TOPIC related answers: 48 -> 13
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21 -> 4
PARTIALLY_CORRECT -> OFF_TOPIC: 14 -> 3
CORRECT F1: 0.533 -> 0.483
```

This shows the off-topic boundary can be improved, but the current candidate design over-corrects and harms correct-answer protection.

## Tradeoffs

What improved in candidates:

- false `OFF_TOPIC` related-answer count dropped sharply
- `MISSING_KEY_CONCEPT -> OFF_TOPIC` dropped sharply
- `PARTIALLY_CORRECT -> OFF_TOPIC` dropped sharply
- `OFF_TOPIC` F1 improved in candidate runs

What regressed:

- all candidates dropped `CORRECT` F1 below the hard gate
- `MISSING_KEY_CONCEPT` F1 decreased slightly in all candidates
- `INCORRECT` F1 decreased in all candidates

## Remaining Weaknesses

The default still has:

- 48 false `OFF_TOPIC` related-answer predictions
- 21 `MISSING_KEY_CONCEPT -> OFF_TOPIC` errors
- 14 `PARTIALLY_CORRECT -> OFF_TOPIC` errors
- weak `MISSING_KEY_CONCEPT` F1
- weak `PARTIALLY_CORRECT` F1

## Recommendation For Step 24

Recommended next step:

```text
Step 24: design a more surgical correct-preserving OFF_TOPIC arbitration policy.
```

Evidence:

The Step 23 candidates prove that false `OFF_TOPIC` can be reduced, but the broad relaxation strategy damages `CORRECT` F1. Step 24 should test a narrower rule that only rescues related incomplete answers when semantic similarity is borderline and does not alter high-confidence correct paraphrase handling.

Suggested Step 24 acceptance gates:

- keep `CORRECT` F1 >= `0.533`
- keep `MISCONCEPTION` F1 >= `0.947`
- keep `MISSING_KEY_CONCEPT` F1 > `0.000`
- reduce false `OFF_TOPIC` below `48`
- reduce `MISSING_KEY_CONCEPT -> OFF_TOPIC` below `21`
- reduce `PARTIALLY_CORRECT -> OFF_TOPIC` below `14`

Do not integrate into UI yet. Do not train a classifier yet. The next evidence-supported move is a narrower off-topic arbitration experiment that preserves correct-answer performance.
