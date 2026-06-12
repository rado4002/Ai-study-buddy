# Middle-Label Separation Audit

## Purpose

Step 27 audits the remaining weakness in the selected hybrid evaluator without changing evaluator behavior.

The focus is the middle-label region:

```text
PARTIALLY_CORRECT
MISSING_KEY_CONCEPT
INCORRECT
```

No policies, thresholds, aliases, misconception patterns, dataset rows, UI, quiz, correction, prompts, LLM, RAG, database behavior, training, or default policy changed.

## Current Official Baseline

Current default policy:

```text
semantic_correct_margin_guard
```

Current semantic-enabled metrics:

```text
hybrid accuracy: 0.575
CORRECT F1: 0.737
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.860
PARTIALLY_CORRECT F1: 0.281
MISSING_KEY_CONCEPT F1: 0.097
INCORRECT F1: 0.397
```

Semantic validation passed:

```text
sentence-transformers import: ok
all-MiniLM-L6-v2 model load: ok
encoding test: ok
cosine similarity: 0.16447227543522283
```

Audit trace confirmed:

```text
policy_name: semantic_correct_margin_guard
```

## Audit Script

Script:

```text
training/answer_evaluation/analyze_middle_label_errors.py
```

The script uses:

```text
HybridAnswerEvaluator(...).evaluate_with_trace(...)
```

It does not duplicate evaluator decision logic. It reads the evaluator trace and dataset metadata to classify residual errors for analysis.

Output folder:

```text
training/answer_evaluation/analysis/middle_label_audit/
```

CSV outputs:

```text
middle_label_predictions.csv
middle_label_errors.csv
partial_vs_missing_confusions.csv
missing_vs_incorrect_confusions.csv
partial_vs_incorrect_confusions.csv
middle_label_dataset_review_candidates.csv
middle_label_next_action_summary.csv
```

## Main Middle-Label Confusions

Overall:

```text
total middle-label rows: 136
middle-label errors: 102
```

Top confusion counts:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
PARTIALLY_CORRECT -> INCORRECT: 17
INCORRECT -> MISSING_KEY_CONCEPT: 7
INCORRECT -> OFF_TOPIC: 6
PARTIALLY_CORRECT -> CORRECT: 6
PARTIALLY_CORRECT -> MISSING_KEY_CONCEPT: 6
CORRECT -> MISSING_KEY_CONCEPT: 6
INCORRECT -> PARTIALLY_CORRECT: 4
MISSING_KEY_CONCEPT -> OFF_TOPIC: 4
MISCONCEPTION -> INCORRECT: 4
```

Focused middle-label boundary files:

```text
PARTIALLY_CORRECT <-> MISSING_KEY_CONCEPT: 8
MISSING_KEY_CONCEPT <-> INCORRECT: 36
PARTIALLY_CORRECT <-> INCORRECT: 21
```

Errors by final decision rule:

```text
INCORRECT: 53
MISSING_KEY_CONCEPT: 19
OFF_TOPIC: 13
PARTIALLY_CORRECT: 9
CORRECT: 8
```

## Action Counts

Primary action counts:

```text
improve_missing_incorrect_rule: 39
leave_as_known_limitation: 23
refine_concept_metadata: 17
likely_classifier_needed: 15
improve_partial_missing_rule: 8
```

Focused counts:

```text
dataset-review candidate count: 17
classifier-needed candidate count: 15
```

The largest specific action is `improve_missing_incorrect_rule`, driven mainly by:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
INCORRECT -> MISSING_KEY_CONCEPT: 7
INCORRECT -> PARTIALLY_CORRECT: 3
```

## Root Causes

### Concept Metadata Problem

Count:

```text
refine_concept_metadata: 17
```

Evidence:

These are mostly `PARTIALLY_CORRECT -> INCORRECT` rows where the expected partial answer had zero detected concept coverage. That means the row may be related in human terms, but the current concept metadata does not expose enough detectable overlap.

Typical evidence:

```text
Expected partial answer had zero detected concept coverage.
```

This suggests targeted concept metadata review is useful, but it is not the largest bucket.

### Evaluator Rule Boundary Problem

Count:

```text
improve_missing_incorrect_rule: 39
improve_partial_missing_rule: 8
total direct rule-boundary actions: 47
```

Evidence:

The largest confusion is `MISSING_KEY_CONCEPT -> INCORRECT` with 29 rows. These rows are related enough to be labeled missing-key-concept in the dataset, but the current evaluator falls back to `INCORRECT`.

The next relevant direct boundary is `PARTIALLY_CORRECT -> MISSING_KEY_CONCEPT` or the reverse, with 8 rows total.

This is the dominant root cause group.

### Dataset Label Ambiguity

Count:

```text
dataset-review candidate count: 17
```

Evidence:

Rows were flagged when expected labels, concept metadata, detected coverage, semantic similarity, or missing-concept metadata looked inconsistent or ambiguous.

This is meaningful, but smaller than the direct rule-boundary count.

### Semantic Limitation

Count:

```text
likely_classifier_needed: 15
```

Evidence:

These rows often have medium semantic similarity or cross-label semantic signals that fixed thresholds do not separate cleanly.

Examples by pair:

```text
CORRECT -> MISSING_KEY_CONCEPT: 5
MISCONCEPTION -> INCORRECT: 4
CORRECT -> INCORRECT: 3
CORRECT -> PARTIALLY_CORRECT: 2
INCORRECT -> PARTIALLY_CORRECT: 1
```

This is evidence that learned judgment may eventually help, but it is not the immediate largest source of middle-label errors.

### Classifier-Needed Case

Count:

```text
classifier-needed candidate count: 15
```

The classifier-needed bucket is real, but it is smaller than the rule-boundary and metadata buckets combined:

```text
rule-boundary actions: 47
metadata review actions: 17
classifier-needed actions: 15
```

Classifier planning should wait until the deterministic middle-label boundary and metadata problems are separated more cleanly.

## Decision

Recommended Step 28:

```text
Step 28B: narrow middle-label rule refinement
```

Reason:

The largest evidence-backed bucket is direct evaluator boundary behavior, especially `MISSING_KEY_CONCEPT` versus `INCORRECT`.

The Step 28 scope should be narrow:

```text
MISSING_KEY_CONCEPT <-> INCORRECT first
PARTIALLY_CORRECT <-> MISSING_KEY_CONCEPT second
preserve semantic_correct_margin_guard as the default baseline
do not change OFF_TOPIC arbitration unless a row is directly involved
do not add aliases or misconception patterns in the same step
```

Concept metadata cleanup should be tracked as a secondary follow-up because 17 rows show zero or inconsistent concept evidence. Classifier design should remain deferred because only 15 rows were assigned as likely classifier-needed.

## Remaining Risks

- The action classifier is an analysis heuristic, not evaluator truth.
- Semantic model access is still required for promotion-grade audit evidence.
- Middle labels remain inherently fuzzy, especially when student answers are short.
- Future rule refinements could harm the strong `CORRECT`, `MISCONCEPTION`, or `OFF_TOPIC` gains if not gated tightly.
