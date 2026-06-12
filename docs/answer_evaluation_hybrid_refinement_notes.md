# Hybrid Evaluator Refinement Notes

## Purpose

This document records Step 16: refining the first `HybridAnswerEvaluator` decision logic after its initial evaluation on `cs_short_answer_dataset_v2.csv`.

The first hybrid evaluator proved that concept coverage and misconception rules can recover labels that similarity never predicted, but it over-labeled many rows as `MISSING_KEY_CONCEPT`. The refinement focuses on reducing those false positives while preserving non-zero performance for `MISSING_KEY_CONCEPT` and `MISCONCEPTION`.

## What Changed

The decision priority was clarified and updated in `services/answer_evaluation/hybrid_evaluator.py`:

1. `OFF_TOPIC`
2. strong `CORRECT`
3. strong `MISCONCEPTION`
4. `MISSING_KEY_CONCEPT`
5. `PARTIALLY_CORRECT`
6. `INCORRECT`

Specific logic changes:

- Very low similarity now returns `OFF_TOPIC` before concept checks.
- Strong correct answers are protected before missing-concept logic.
- `MISCONCEPTION` requires a detector match with sufficient confidence.
- `MISSING_KEY_CONCEPT` now requires:
  - similarity at or above the related-answer threshold
  - at least one expected concept present
  - at least one expected concept missing
  - no higher-priority misconception decision
- The default related-answer threshold was raised from `0.35` to `0.45`.
- The default off-topic threshold was raised from `0.20` to `0.25`.
- The default correct coverage threshold was lowered from `0.80` to `0.66` to reduce false missing-concept labels for strong paraphrases.

## Why The Previous Hybrid Over-Labeled Missing Concepts

The previous decision logic allowed `MISSING_KEY_CONCEPT` whenever concepts were missing and similarity was at least `0.35`.

That was too broad. Many answers are missing concepts simply because they are wrong, off-topic, or expressed with different wording. Without requiring at least one expected concept to be present, the evaluator treated many weak answers as related-but-incomplete. This caused false positives for `MISSING_KEY_CONCEPT` across `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, `MISCONCEPTION`, and `OFF_TOPIC` rows.

The refined logic makes missing-concept diagnosis more conservative: it must see evidence that the student is answering in the right conceptual area before labeling the answer as missing a key concept.

## Results After Refinement

Dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Accuracy:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.300
```

Per-label F1 comparison:

```text
label,lexical_f1,semantic_f1,hybrid_f1
CORRECT,0.049,0.459,0.222
PARTIALLY_CORRECT,0.102,0.294,0.200
MISSING_KEY_CONCEPT,0.000,0.000,0.105
MISCONCEPTION,0.000,0.000,0.222
INCORRECT,0.382,0.455,0.354
OFF_TOPIC,0.583,0.748,0.597
```

Hybrid metrics after refinement:

```text
label,precision,recall,f1
CORRECT,1.000,0.125,0.222
PARTIALLY_CORRECT,0.300,0.150,0.200
MISSING_KEY_CONCEPT,0.091,0.125,0.105
MISCONCEPTION,1.000,0.125,0.222
INCORRECT,0.237,0.700,0.354
OFF_TOPIC,0.622,0.575,0.597
```

Hybrid confusion matrix after refinement:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,5,4,23,0,8,0
PARTIALLY_CORRECT,0,6,9,0,21,4
MISSING_KEY_CONCEPT,0,2,5,0,24,9
MISCONCEPTION,0,4,11,5,20,0
INCORRECT,0,4,7,0,28,1
OFF_TOPIC,0,0,0,0,17,23
```

## Before And After Hybrid Comparison

Initial hybrid result from Step 15:

```text
Hybrid accuracy: 0.192
CORRECT F1: 0.095
PARTIALLY_CORRECT F1: 0.125
MISSING_KEY_CONCEPT F1: 0.205
MISCONCEPTION F1: 0.222
INCORRECT F1: 0.112
OFF_TOPIC F1: 0.415
```

Refined hybrid result from Step 16:

```text
Hybrid accuracy: 0.300
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.105
MISCONCEPTION F1: 0.222
INCORRECT F1: 0.354
OFF_TOPIC F1: 0.597
```

The refinement improved:

- overall accuracy: `0.192 -> 0.300`
- `CORRECT` F1: `0.095 -> 0.222`
- `PARTIALLY_CORRECT` F1: `0.125 -> 0.200`
- `INCORRECT` F1: `0.112 -> 0.354`
- `OFF_TOPIC` F1: `0.415 -> 0.597`

The tradeoff is that `MISSING_KEY_CONCEPT` F1 dropped from `0.205` to `0.105`, but it remained above `0.000`. `MISCONCEPTION` F1 stayed at `0.222`.

## Did Target Labels Stay Above Zero?

Yes.

```text
MISSING_KEY_CONCEPT F1: 0.105
MISCONCEPTION F1: 0.222
```

This means the refined hybrid still detects the two labels similarity missed entirely.

## Did CORRECT And OFF_TOPIC Improve?

Yes.

Compared with the initial hybrid evaluator:

```text
CORRECT F1: 0.095 -> 0.222
OFF_TOPIC F1: 0.415 -> 0.597
```

The refined hybrid is still weaker than the semantic baseline on both labels, but it recovered a meaningful amount of performance while keeping diagnostic labels active.

## Remaining Risks

- `MISSING_KEY_CONCEPT` precision remains low at `0.091`.
- Correct answers are still often mislabeled as missing key concepts.
- `MISCONCEPTION` recall remains low because the rule set is small.
- `OFF_TOPIC` is improved but still weaker than semantic similarity.
- The hybrid evaluator still relies on lexical similarity by default in the evaluation script.
- Concept aliases are not rich enough for many valid paraphrases.

## Recommendation

The refinement is an improvement, but the hybrid evaluator is still not ready for UI integration.

Next steps should be:

1. Expand concept aliases using reviewed dataset examples.
2. Add misconception patterns from missed `MISCONCEPTION` rows.
3. Consider using semantic similarity inside the hybrid evaluator when available.
4. Re-evaluate after each small change.

The hybrid evaluator is now a more balanced diagnostic baseline, but it still needs better concept coverage and misconception recall before becoming user-facing.
