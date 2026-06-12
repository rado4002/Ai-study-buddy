# Zero-Coverage Missing-Concept Review

## Purpose

Step 29 reviewed the remaining `MISSING_KEY_CONCEPT -> INCORRECT` failures after Step 28.

Step 28 showed that a narrow rule could not safely fix the largest missing-vs-incorrect bucket because all 29 targeted rows had:

```text
concept_coverage_ratio: 0.0000
present_concepts: empty
```

That means a concept-evidence-based evaluator rule has no positive concept signal to use. Step 29 therefore produced review artifacts and proposals only. It did not change evaluator behavior, dataset rows, aliases, thresholds, or default policy.

## Current Official Baseline

Current official evaluator:

```text
default policy: semantic_correct_margin_guard
hybrid accuracy: 0.575
```

Current hybrid F1:

```text
CORRECT: 0.737
PARTIALLY_CORRECT: 0.281
MISSING_KEY_CONCEPT: 0.097
MISCONCEPTION: 0.947
INCORRECT: 0.397
OFF_TOPIC: 0.860
```

## Targeted Issue

The targeted slice was:

```text
expected_label: MISSING_KEY_CONCEPT
predicted_label: INCORRECT
concept coverage: zero
targeted rows: 29
```

Semantic baseline labels inside the targeted set:

```text
INCORRECT: 19
PARTIALLY_CORRECT: 6
OFF_TOPIC: 4
```

This blocks safe rule refinement because the evaluator cannot distinguish "missing central concept but related" from "too weak or wrong" using concept overlap when no expected concepts are detected.

## Review Outputs

Generated folder:

```text
training/answer_evaluation/analysis/zero_coverage_mkc_review/
```

Generated files:

- `zero_coverage_mkc_rows.csv`
- `zero_coverage_mkc_diagnosis.csv`
- `proposed_key_concept_metadata_updates.csv`
- `proposed_alias_candidates.csv`
- `dataset_label_review_candidates.csv`
- `zero_coverage_mkc_summary.csv`

## Diagnosis Counts

From `zero_coverage_mkc_diagnosis.csv`:

```text
classifier_likely_needed: 9
student_answer_has_no_usable_concept_signal: 9
metadata_key_concepts_too_narrow: 5
metadata_missing_alias_needed: 4
semantic_related_but_literal_concepts_absent: 2
expected_label_may_be_too_generous: 0
leave_as_known_limitation: 0
```

Aggregate proposal counts:

```text
safe metadata fix count: 5
alias candidate count: 4
dataset label review count: 18
classifier-needed count: 9
known limitation count: 0
```

## Proposed Fixes

Metadata proposals:

```text
count: 5
risk: medium
```

These mostly identify rows where dataset `missing_concepts` use shorthand terms that do not align exactly with evaluator-visible `key_concepts`.

Alias proposals:

```text
count: 4
low risk: 1
medium risk: 2
high risk: 1
```

Proposed alias candidates are intentionally conservative and reusable. The review did not add them to `concept_coverage.py`.

Dataset label review candidates:

```text
count: 18
```

These rows either have weak semantic evidence with no concept signal or sit in a middle semantic range where fixed rules cannot reliably separate `MISSING_KEY_CONCEPT` from `INCORRECT`.

Classifier-needed cases:

```text
count: 9
```

These are not good candidates for more threshold or rule tuning. They likely require learned features or explicit human-reviewed label decisions.

Known limitations:

```text
count: 0
```

No row was marked as a pure known limitation because every targeted row appears to need either label review, metadata review, alias review, or classifier planning.

## Decision For Step 30

Recommended next step:

```text
Step 30C: dataset label review
```

Reason:

The largest actionable bucket is dataset-boundary review: 18 of 29 targeted rows are label-review candidates. Metadata and alias proposals exist, but together they cover only 9 rows and most are medium or high risk. Applying aliases or metadata updates before label review would risk encoding ambiguous `MISSING_KEY_CONCEPT` labels into the evaluator.

Step 30 should review the targeted rows and decide whether each expected `MISSING_KEY_CONCEPT` label is still appropriate given zero concept coverage. After that, low-risk metadata or alias updates can be considered in a separate controlled step.

## Remaining Risks

- The review classifications are heuristic and proposal-only.
- Some rows are semantically related but intentionally too vague; label policy must decide whether those belong in `MISSING_KEY_CONCEPT` or `INCORRECT`.
- Adding broad aliases would inflate middle-label predictions and could recreate the Step 28 failure mode.
- Classifier planning should wait until labels and metadata are reviewed.
