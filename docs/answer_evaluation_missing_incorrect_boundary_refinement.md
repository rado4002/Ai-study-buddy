# Missing vs Incorrect Boundary Refinement

## Purpose

Step 28 tested one narrow refinement for the largest remaining middle-label boundary:

```text
MISSING_KEY_CONCEPT vs INCORRECT
```

This was a controlled evaluator experiment. No UI, quiz, correction, prompts, LLM, RAG, database behavior, dataset rows, training, misconception patterns, broad aliases, `OFF_TOPIC` logic, `CORRECT` protection logic, or `MISCONCEPTION` logic changed.

## Current Official Baseline

Current default policy:

```text
semantic_correct_margin_guard
```

Semantic validation passed:

```text
sentence-transformers import: ok
all-MiniLM-L6-v2 model load: ok
encoding test: ok
cosine similarity: 0.16447227543522283
```

Current official metrics:

```text
lexical accuracy: 0.308
semantic accuracy: 0.408
hybrid accuracy: 0.575
```

Hybrid F1:

```text
CORRECT: 0.737
PARTIALLY_CORRECT: 0.281
MISSING_KEY_CONCEPT: 0.097
MISCONCEPTION: 0.947
INCORRECT: 0.397
OFF_TOPIC: 0.860
```

Audit trace confirmed:

```text
policy_name: semantic_correct_margin_guard
```

## Boundary Evidence

Inspected files:

```text
training/answer_evaluation/analysis/middle_label_audit/missing_vs_incorrect_confusions.csv
training/answer_evaluation/analysis/middle_label_audit/middle_label_next_action_summary.csv
training/answer_evaluation/analysis/middle_label_audit/middle_label_dataset_review_candidates.csv
```

Exact focused boundary counts:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
INCORRECT -> MISSING_KEY_CONCEPT: 7
total: 36
```

Common topics were distributed rather than concentrated:

```text
Variable: 3
Sorting: 3
Stack: 2
Recursion: 2
Queue: 2
Linked List: 2
Graph: 2
Function: 2
Inheritance: 2
Database Table: 2
Class/Object: 2
Foreign Key: 2
Algorithm: 2
```

Common final decision rules:

```text
INCORRECT: 29
MISSING_KEY_CONCEPT: 7
```

Important finding:

All 29 `MISSING_KEY_CONCEPT -> INCORRECT` rows had:

```text
concept_coverage_ratio: 0.0000
present_concepts: empty
```

The 7 `INCORRECT -> MISSING_KEY_CONCEPT` rows had partial concept overlap, usually one present concept and two missing concepts.

Interpretation:

The main missed `MISSING_KEY_CONCEPT` cases are not easily fixable by a narrow rule that requires existing concept or alias evidence. They point more toward concept metadata, concept wording, or dataset-review work than a safe evaluator boundary tweak.

## Candidate Tested

Candidate policy:

```text
missing_incorrect_boundary_guard_v1
```

The candidate was based on:

```text
semantic_correct_margin_guard
```

Candidate scope:

- Preserve high-confidence `MISCONCEPTION`.
- Preserve high-confidence `CORRECT`.
- Preserve strict unrelated `OFF_TOPIC`.
- Only adjust the `MISSING_KEY_CONCEPT` vs `INCORRECT` boundary.
- Prefer `MISSING_KEY_CONCEPT` only when semantic similarity is related, at least one expected concept is present, some concepts are missing, coverage is low or partial, and semantic baseline does not strongly support `CORRECT`.

## Comparison Results

Script:

```text
training/answer_evaluation/compare_missing_incorrect_boundary.py
```

Outputs:

```text
training/answer_evaluation/analysis/missing_incorrect_boundary_comparison.csv
training/answer_evaluation/analysis/missing_incorrect_boundary_error_summary.csv
```

Comparison:

```text
candidate,accuracy,total_errors,MISSING_KEY_CONCEPT_F1,MISSING_KEY_CONCEPT_recall,MISSING_KEY_CONCEPT_precision,INCORRECT_F1,INCORRECT_recall,INCORRECT_precision,MISSING_KEY_CONCEPT_to_INCORRECT,INCORRECT_to_MISSING_KEY_CONCEPT,CORRECT_F1,MISCONCEPTION_F1,OFF_TOPIC_F1,PARTIALLY_CORRECT_F1,passes_gates
current_default_control,0.575,102,0.097,0.075,0.136,0.397,0.575,0.303,29,7,0.737,0.947,0.860,0.281,false
missing_incorrect_boundary_guard_v1,0.554,107,0.114,0.100,0.133,0.397,0.575,0.303,29,8,0.737,0.947,0.860,0.082,false
```

## Promotion Gates

Hard gates:

```text
semantic validation must pass
accuracy >= 0.575, or improve MISSING_KEY_CONCEPT meaningfully with no major overall regression
total errors <= 102
CORRECT F1 >= 0.70
MISCONCEPTION F1 >= 0.90
OFF_TOPIC F1 >= 0.84
MISSING_KEY_CONCEPT F1 > 0.097
INCORRECT F1 >= 0.38
PARTIALLY_CORRECT F1 >= 0.25
MISSING_KEY_CONCEPT -> INCORRECT < 29
INCORRECT -> MISSING_KEY_CONCEPT <= 7
```

Gate result:

```text
missing_incorrect_boundary_guard_v1 failed.
```

Failed gates:

```text
accuracy: 0.554 < 0.575
total errors: 107 > 102
MISSING_KEY_CONCEPT -> INCORRECT: 29, unchanged
INCORRECT -> MISSING_KEY_CONCEPT: 8 > 7
PARTIALLY_CORRECT F1: 0.082 < 0.25
```

Passed or preserved:

```text
CORRECT F1: 0.737
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.860
INCORRECT F1: 0.397
MISSING_KEY_CONCEPT F1: 0.114
```

The `MISSING_KEY_CONCEPT` F1 increase was not enough to justify the broader regression and did not meet the primary improvement goal.

## Default Policy Decision

Default policy did not change.

The official default remains:

```text
semantic_correct_margin_guard
```

The candidate remains explicitly selectable for experiment comparison only:

```text
missing_incorrect_boundary_guard_v1
```

## Before And After

Because no candidate was promoted, final official metrics remain:

```text
hybrid accuracy: 0.575
total errors: 102
CORRECT F1: 0.737
PARTIALLY_CORRECT F1: 0.281
MISSING_KEY_CONCEPT F1: 0.097
MISCONCEPTION F1: 0.947
INCORRECT F1: 0.397
OFF_TOPIC F1: 0.860
```

Boundary counts remain:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
INCORRECT -> MISSING_KEY_CONCEPT: 7
```

Candidate-only result:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
INCORRECT -> MISSING_KEY_CONCEPT: 8
```

## Tradeoffs

The candidate did show that more rows can be pushed into `MISSING_KEY_CONCEPT`, but the added predictions mostly harmed adjacent labels.

Main tradeoffs:

- `MISSING_KEY_CONCEPT` F1 improved from `0.097` to `0.114`.
- Primary target count did not improve: `MISSING_KEY_CONCEPT -> INCORRECT` stayed `29`.
- Secondary target worsened: `INCORRECT -> MISSING_KEY_CONCEPT` increased from `7` to `8`.
- `PARTIALLY_CORRECT` F1 collapsed from `0.281` to `0.082`.
- Total errors increased from `102` to `107`.

This confirms that a narrow rule based only on existing concept overlap cannot solve the largest missed `MISSING_KEY_CONCEPT` bucket, because those rows have no detected concept overlap.

## Remaining Weaknesses

- Many expected `MISSING_KEY_CONCEPT` rows use wording that does not match current key concepts or aliases.
- Some incorrect answers contain one expected term, which can look like missing-key-concept evidence.
- The boundary is not concentrated in one topic, so topic-specific rules would be brittle.
- `PARTIALLY_CORRECT` is highly sensitive to this boundary and needs protection in any future refinement.

## Recommendation For Step 29

Recommended next step:

```text
Step 29: concept metadata and dataset-boundary review for MISSING_KEY_CONCEPT rows with zero detected coverage.
```

Reason:

The largest target bucket, `MISSING_KEY_CONCEPT -> INCORRECT`, did not respond to a safe narrow rule because all 29 rows had zero present concept evidence. The next useful step should inspect whether the dataset key concepts, missing concepts, and feedback hints expose enough machine-detectable evidence before trying another evaluator rule.

Do not add broad aliases or new policies in Step 29. Start with an audit/review plan and only propose narrow metadata changes if they are reusable and not benchmark-row memorization.
