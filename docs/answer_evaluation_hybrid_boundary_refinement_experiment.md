# Hybrid Boundary Refinement Experiment

## Purpose

Step 22A tested controlled boundary-refinement candidates using the Step 21 residual-error triage.

The goal was not to tune rules randomly. The goal was to test small candidate interventions, compare them objectively, and promote only a candidate that passed acceptance gates.

No UI, quiz, correction, prompts, LLM, RAG, database, dataset rows, training, lexical baseline, or semantic baseline behavior changed.

## Triage Evidence Used

Step 21 identified 135 residual errors from the selected `combined_semantic_hybrid` policy.

Top causes:

```text
off_topic_guard_too_aggressive: 48
missing_concept_logic_too_aggressive: 28
misconception_pattern_gap: 19
concept_alias_gap: 17
partial_incorrect_boundary_ambiguous: 10
semantic_guard_too_strong: 7
semantic_signal_insufficient: 5
partial_missing_boundary_ambiguous: 1
```

Top confused pairs before Step 22A:

```text
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
CORRECT -> MISSING_KEY_CONCEPT: 14
MISSING_KEY_CONCEPT -> INCORRECT: 13
MISCONCEPTION -> INCORRECT: 12
```

## Candidate Interventions

Candidates tested:

```text
current_best_control
off_topic_boundary_relaxed
missing_concept_conservative_v2
concept_alias_expansion_v2
misconception_pattern_expansion_v2
combined_boundary_refinement_v2
```

Candidate intent:

- `current_best_control`: existing `combined_semantic_hybrid` policy.
- `off_topic_boundary_relaxed`: reduce false `OFF_TOPIC` predictions for related weak answers.
- `missing_concept_conservative_v2`: reduce false `MISSING_KEY_CONCEPT` predictions.
- `concept_alias_expansion_v2`: add scoped reusable CS concept aliases.
- `misconception_pattern_expansion_v2`: add scoped high-confidence misconception patterns.
- `combined_boundary_refinement_v2`: combine boundary relaxation, conservative missing-concept logic, alias expansion, and misconception expansion.

## Results Table

```text
candidate,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_F1
current_best_control,0.438,0.533,0.211,0.103,0.667,0.392,0.625
off_topic_boundary_relaxed,0.454,0.483,0.262,0.100,0.667,0.383,0.792
missing_concept_conservative_v2,0.438,0.483,0.279,0.000,0.667,0.392,0.625
concept_alias_expansion_v2,0.446,0.533,0.241,0.123,0.667,0.409,0.625
misconception_pattern_expansion_v2,0.504,0.533,0.214,0.111,0.947,0.432,0.625
combined_boundary_refinement_v2,0.542,0.533,0.349,0.000,0.947,0.430,0.792
```

Focused error summary:

```text
candidate,total_errors,false_OFF_TOPIC,MKC_false_positive,MKC_false_negative,PC_false_positive,PC_false_negative,correct_downgraded,MISCONCEPTION_to_INCORRECT
current_best_control,135,48,34,36,11,34,24,12
off_topic_boundary_relaxed,131,21,36,36,13,32,26,13
missing_concept_conservative_v2,135,48,11,40,34,28,26,12
concept_alias_expansion_v2,133,48,36,35,11,33,24,12
misconception_pattern_expansion_v2,119,48,28,36,10,34,24,3
combined_boundary_refinement_v2,110,21,10,40,31,25,24,4
```

CSV outputs:

```text
training/answer_evaluation/analysis/hybrid_boundary_refinement_comparison.csv
training/answer_evaluation/analysis/hybrid_boundary_refinement_error_summary.csv
```

## Objective Acceptance Gates

Hard gates:

```text
accuracy > semantic baseline 0.408
MISCONCEPTION F1 >= 0.60
CORRECT F1 >= 0.50
MISSING_KEY_CONCEPT F1 > 0.000
no severe OFF_TOPIC F1 collapse
```

Gate results:

| Candidate | Hard gate result | Reason |
|---|---|---|
| current_best_control | Pass | Baseline control remained above semantic accuracy and kept diagnosis labels above zero. |
| off_topic_boundary_relaxed | Fail | `CORRECT` F1 dropped below 0.50. |
| missing_concept_conservative_v2 | Fail | `MISSING_KEY_CONCEPT` F1 collapsed to 0.000. |
| concept_alias_expansion_v2 | Pass | Slight improvement, all hard gates passed. |
| misconception_pattern_expansion_v2 | Pass | Strong accuracy and misconception gains, all hard gates passed. |
| combined_boundary_refinement_v2 | Fail | Highest accuracy, but `MISSING_KEY_CONCEPT` F1 collapsed to 0.000. |

## Winning Candidate

Selected candidate:

```text
misconception_pattern_expansion_v2
```

Why it won:

- Passed every hard gate.
- Improved accuracy from `0.438` to `0.504`.
- Reduced total errors from `135` to `119`.
- Improved `MISCONCEPTION` F1 from `0.667` to `0.947`.
- Reduced `MISCONCEPTION -> INCORRECT` from `12` to `3`.
- Preserved `CORRECT` F1 at `0.533`.
- Preserved non-zero `MISSING_KEY_CONCEPT` F1, improving it slightly from `0.103` to `0.111`.
- Did not collapse `OFF_TOPIC` F1.

`combined_boundary_refinement_v2` was not selected even though it had the highest accuracy (`0.542`) because it failed the hard gate for `MISSING_KEY_CONCEPT` by dropping F1 to `0.000`.

## Default Policy Change

The default `HybridAnswerEvaluator` policy changed from:

```text
combined_semantic_hybrid
```

to:

```text
misconception_pattern_expansion_v2
```

All prior policies remain available for explicit comparison.

## Before And After Metrics

Before Step 22A:

```text
Hybrid accuracy: 0.438
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.211
MISSING_KEY_CONCEPT F1: 0.103
MISCONCEPTION F1: 0.667
INCORRECT F1: 0.392
OFF_TOPIC F1: 0.625
```

After Step 22A:

```text
Hybrid accuracy: 0.504
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.214
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.947
INCORRECT F1: 0.432
OFF_TOPIC F1: 0.625
```

Baseline comparison after selection:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.504
```

## Before And After Top Confusions

Before:

```text
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
CORRECT -> MISSING_KEY_CONCEPT: 14
MISSING_KEY_CONCEPT -> INCORRECT: 13
MISCONCEPTION -> INCORRECT: 12
```

After:

```text
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
CORRECT -> MISSING_KEY_CONCEPT: 14
MISSING_KEY_CONCEPT -> INCORRECT: 13
INCORRECT -> OFF_TOPIC: 10
```

The misconception expansion mainly removed `MISCONCEPTION -> INCORRECT` as a top failure, reducing it from `12` to `3`.

## Before And After Cause Counts

Before:

```text
off_topic_guard_too_aggressive: 48
missing_concept_logic_too_aggressive: 28
misconception_pattern_gap: 19
concept_alias_gap: 17
partial_incorrect_boundary_ambiguous: 10
semantic_guard_too_strong: 7
semantic_signal_insufficient: 5
partial_missing_boundary_ambiguous: 1
```

After:

```text
off_topic_guard_too_aggressive: 48
missing_concept_logic_too_aggressive: 28
concept_alias_gap: 17
partial_incorrect_boundary_ambiguous: 10
semantic_guard_too_strong: 7
semantic_signal_insufficient: 5
misconception_pattern_gap: 3
partial_missing_boundary_ambiguous: 1
```

## Tradeoffs

Benefits:

- Highest gate-passing accuracy.
- Large misconception recall improvement.
- No false misconception precision collapse.
- `MISSING_KEY_CONCEPT` remains above zero.
- Default remains explainable through `evaluate_with_trace`.

Costs:

- `OFF_TOPIC` over-prediction remains unchanged.
- `MISSING_KEY_CONCEPT -> OFF_TOPIC` remains unchanged.
- `PARTIALLY_CORRECT` remains weak.
- The best non-selected candidate for off-topic boundaries failed a hard `CORRECT` F1 gate.
- Further gains likely require a narrower off-topic intervention, not a combined broad boundary change.

## Remaining Weaknesses

The main remaining issues are:

- false `OFF_TOPIC` predictions for related answers
- weak `MISSING_KEY_CONCEPT` recall and precision
- weak `PARTIALLY_CORRECT` separation
- correct answers still downgraded when concept coverage is incomplete

## Recommendation For Step 23

Recommended next step:

```text
Step 23: focused off-topic boundary experiment with stricter acceptance gates for CORRECT and MISSING_KEY_CONCEPT.
```

Reason:

Step 22A solved most of the misconception-pattern gap without damaging hard-gated labels. The next dominant failure is still `off_topic_guard_too_aggressive` with 48 errors. A future intervention should target only the off-topic boundary while preserving:

- `CORRECT` F1 >= 0.533
- `MISSING_KEY_CONCEPT` F1 > 0.000
- `MISCONCEPTION` F1 >= 0.90
- accuracy above 0.504 if possible

Do not integrate into UI yet. Do not start classifier training yet. The next evidence-supported move is a narrow off-topic boundary experiment.
