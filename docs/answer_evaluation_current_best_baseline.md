# Current Best Answer Evaluation Baseline

## Purpose

This document records the current best baseline for the Student Answer Evaluation subsystem after Step 26 semantic revalidation.

The evaluator is still internal. It is not integrated into the Streamlit UI, quiz generation, correction workflow, RAG, LLM prompts, or database.

## Dataset

Evaluation dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Dataset summary:

```text
total rows: 240
labels: 6
rows per label: 40
domain: Computer Science short answers
```

## Evaluators Compared

Three evaluator families were compared:

- Lexical baseline: `SimilarityAnswerEvaluator(use_semantic_model=False)`
- Semantic baseline: `SimilarityAnswerEvaluator(use_semantic_model=True)`
- Hybrid baseline: `HybridAnswerEvaluator` with default `semantic_correct_margin_guard` policy

The selected hybrid policy combines:

- lexical similarity
- semantic similarity when available
- concept coverage
- high-confidence misconception rules
- conservative missing-concept logic
- existing feedback generation

## Final Metrics

Accuracy:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.575
```

Per-label F1:

```text
label,lexical_f1,semantic_f1,hybrid_f1
CORRECT,0.049,0.459,0.737
PARTIALLY_CORRECT,0.102,0.294,0.281
MISSING_KEY_CONCEPT,0.000,0.000,0.097
MISCONCEPTION,0.000,0.000,0.947
INCORRECT,0.382,0.455,0.397
OFF_TOPIC,0.583,0.748,0.860
```

## Why Hybrid Is The Best Current Baseline

The hybrid evaluator is the best current baseline because it has the highest overall accuracy and is the only evaluator that detects diagnosis-specific labels above zero.

Evidence:

- Hybrid beats semantic accuracy: `0.575` vs `0.408`.
- Hybrid improves `CORRECT` F1 over semantic: `0.737` vs `0.459`.
- Hybrid gives strong `MISCONCEPTION` detection: `0.947` F1 vs semantic `0.000`.
- Hybrid gives non-zero `MISSING_KEY_CONCEPT` detection: `0.097` F1 vs semantic `0.000`.
- Hybrid keeps `OFF_TOPIC` strong: `0.860` F1.

The semantic baseline remains strong for general answer matching, especially `OFF_TOPIC`, but it does not diagnose missing concepts or misconceptions.

## What Hybrid Improves

Compared with the Step 22A `misconception_pattern_expansion_v2` default, the selected `semantic_correct_margin_guard` policy improved:

```text
accuracy: 0.504 -> 0.575
total errors: 119 -> 102
CORRECT F1: 0.533 -> 0.737
OFF_TOPIC F1: 0.625 -> 0.860
false OFF_TOPIC related answers: 48 -> 13
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21 -> 4
PARTIALLY_CORRECT -> OFF_TOPIC: 14 -> 3
```

Preserved metrics:

```text
MISCONCEPTION F1: 0.947
true OFF_TOPIC recall: 1.000
correct regression count: 0
```

## What Remains Weak

The hybrid evaluator is not complete.

Remaining weaknesses:

- `MISSING_KEY_CONCEPT` F1 is still low at `0.097`.
- `PARTIALLY_CORRECT` F1 is low at `0.281`.
- `INCORRECT` F1 is below the semantic baseline: `0.397` vs `0.455`.
- Many related incomplete answers are now classified as `INCORRECT`.
- Missing-concept detection still depends heavily on concept wording and aliases.
- The strongest hybrid behavior depends on local semantic model availability.

## Why It Is Not Ready For UI Integration

The hybrid evaluator is promising, but it should not be user-facing yet.

Reasons:

- Missing-concept diagnosis is still too weak for reliable learning feedback.
- Partial-answer and incorrect-answer boundaries are unstable.
- Related incomplete answers can still be downgraded to `INCORRECT`.
- The evaluator needs another audit pass focused on the selected default policy.
- Local semantic model availability must be handled carefully before any user-facing workflow uses the full hybrid behavior.

## Current Default Policy

`HybridAnswerEvaluator` now defaults to:

```text
semantic_correct_margin_guard
```

Step 26 reran the existing Step 24 correct-preserving `OFF_TOPIC` candidates under semantic-enabled
conditions. `semantic_correct_margin_guard` passed the promotion gates and became the default.
Fallback-only Step 24 metrics remain diagnostic environment evidence, not promotion evidence.

The prior Step 22A policy remains available explicitly:

```text
misconception_pattern_expansion_v2
```

The prior Step 19 policy remains available explicitly:

```text
combined_semantic_hybrid
```

The trace method remains available:

```text
evaluate_with_trace(...)
```

Trace output includes:

- policy name
- lexical similarity
- semantic similarity when available
- semantic baseline label when available
- concept coverage ratio
- present and missing concepts
- misconception details
- final decision rule
- explanation

## Recommendation For Step 27

Do not integrate the evaluator into the UI yet.

Recommended Step 27:

```text
Run a residual middle-label boundary review for MISSING_KEY_CONCEPT, PARTIALLY_CORRECT, and INCORRECT.
```

The likely focus should be:

- weak `MISSING_KEY_CONCEPT` recall and precision
- unstable `PARTIALLY_CORRECT` boundaries
- related incomplete answers now landing in `INCORRECT`
- preserving `MISCONCEPTION` F1 near the current `0.947`

Classifier work is reasonable to design next, but implementation should wait until the remaining rule-fixable and dataset-quality issues are separated.
