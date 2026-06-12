# Dataset v3 Evaluation

## Purpose Of Step 34

Step 34 evaluates `cs_short_answer_dataset_v3.csv` against `cs_short_answer_dataset_v2.csv` before deciding whether v3 should become the frozen benchmark.

This step is evaluation only. It does not change datasets, evaluator logic, aliases, thresholds, UI, RAG, LLM, quiz, correction, prompts, or database code.

## Files Inspected

- `TASKS.md`
- `WORKFLOW.md`
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv`
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`
- `training/answer_evaluation/apply_zero_coverage_mkc_human_dataset_updates.py`
- `docs/answer_evaluation_human_review_implementation_results.md`
- `training/answer_evaluation/compare_evaluators.py`
- `training/answer_evaluation/compare_baselines.py`
- `training/answer_evaluation/evaluate_baseline.py`
- `services/answer_evaluation/`
- existing answer evaluation tests

## Files Created Or Changed

Created:

- `training/answer_evaluation/evaluate_dataset_v3_against_v2.py`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/`
- `tests/test_dataset_v3_evaluation.py`
- `docs/answer_evaluation_dataset_v3_evaluation.md`

Changed:

- `TASKS.md`

## Files Explicitly Not Changed

- `training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv`
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`
- `services/answer_evaluation/concept_coverage.py`
- `services/answer_evaluation/hybrid_evaluator.py`
- `app.py`
- UI code
- RAG code
- LLM code
- quiz code
- correction code
- prompts
- database code

## Evaluation Outputs

Generated folder:

```text
training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/
```

Generated files:

- `dataset_integrity.csv`
- `row_changes.csv`
- `label_distribution_comparison.csv`
- `class_balance_comparison.csv`
- `evaluator_metrics_comparison.csv`
- `per_label_metrics_comparison.csv`
- `confusion_matrix_comparison.csv`
- `label_changed_rows_analysis.csv`
- `metadata_changed_rows_analysis.csv`
- `deferred_rows_integrity.csv`
- `recommendation_summary.csv`

## Dataset Integrity Checks

```text
v2 rows: 240
v3 rows: 240
row count match: true
stable identifiers match: true
changed rows: 14
label changed rows: 9
metadata changed rows: 5
alias changes: 0
deferred rows unchanged: true
```

The detected changes match Step 33A exactly.

## Label Distribution Comparison

```text
label,v2_count,v3_count,delta
CORRECT,40,40,0
PARTIALLY_CORRECT,40,40,0
MISSING_KEY_CONCEPT,40,31,-9
MISCONCEPTION,40,40,0
INCORRECT,40,49,9
OFF_TOPIC,40,40,0
```

v2 was perfectly balanced at 40 rows per label. v3 is no longer perfectly balanced:

```text
v3 min class count: 31
v3 max class count: 49
v3 class count range: 18
```

This imbalance is expected from human label cleanup, but it should be documented before freezing v3.

## Evaluator Metrics Comparison

The script used the existing evaluator comparison path with the same evaluator logic for both datasets.

Semantic metrics were unavailable in this run because the local semantic model path attempted a restricted network request. The comparison therefore includes lexical and fallback hybrid results.

```text
evaluator,metric,v2,v3,delta
lexical,accuracy,0.308333,0.316667,+0.008333
lexical,macro_f1,0.185776,0.186295,+0.000519
hybrid,accuracy,0.437500,0.450000,+0.012500
hybrid,macro_f1,0.425787,0.430930,+0.005143
```

Hybrid per-label F1 changes:

```text
CORRECT: 0.222222 -> 0.222222
PARTIALLY_CORRECT: 0.246154 -> 0.246154
MISSING_KEY_CONCEPT: 0.121951 -> 0.136986
MISCONCEPTION: 0.947368 -> 0.947368
INCORRECT: 0.411765 -> 0.427586
OFF_TOPIC: 0.605263 -> 0.605263
```

The metric changes are caused by benchmark label and metadata cleanup, not evaluator logic changes. No evaluator code, thresholds, policies, or aliases changed.

## Row-Level Impact Of 9 Label Changes

All 9 label changes moved rows from `MISSING_KEY_CONCEPT` to `INCORRECT`.

Rows where the current fallback hybrid prediction now matches the reviewed label:

```text
v1-057
v1-063
v1-081
```

Rows where the current fallback hybrid prediction remains `OFF_TOPIC` even after the reviewed label became `INCORRECT`:

```text
v1-111
v1-165
v1-183
v2-201
v2-207
v2-219
```

The label cleanup improves benchmark trustworthiness because human review found the old `MISSING_KEY_CONCEPT` labels too generous for weak concept evidence. However, the remaining `OFF_TOPIC` predictions show that evaluator behavior still needs a later boundary review before using v3 as final.

## Impact Of 5 Metadata Changes

The 5 metadata changes updated `missing_concepts` only:

```text
v1-039
v1-069
v1-135
v1-141
v1-159
```

The approved changes align missing-concept wording with evaluator-visible key concept wording. No new concepts were added beyond the approved Step 32 metadata fields.

## Alias And Code Change Confirmation

Alias changes applied:

```text
0
```

The approved alias from Step 32 remains deferred to a separate future step. No production alias logic was changed.

Evaluator and application code were not changed.

## Remaining Risks

- Semantic metrics were unavailable in this environment, so v3 should not be frozen solely from fallback hybrid metrics.
- v3 is no longer class-balanced: `MISSING_KEY_CONCEPT` has 31 rows and `INCORRECT` has 49 rows.
- Six of the nine relabeled rows are still predicted as `OFF_TOPIC` by the fallback hybrid evaluator.
- Alias work is still deferred and could affect later concept coverage if approved separately.
- v3 appears cleaner than v2, but it is not yet fully validated as a frozen benchmark.

## Recommendation For Step 35

Recommended next step:

```text
Step 35: do not freeze v3 yet; run a semantic-enabled v3 evaluation or document v3 as a reviewed-but-not-final benchmark candidate.
```

Reason:

v3 passes dataset integrity checks and slightly improves measured fallback metrics, but semantic metrics were unavailable and class balance changed. The safest next step is to rerun comparison in a semantic-enabled environment or explicitly freeze v3 with known limitations only after accepting the imbalance and remaining `OFF_TOPIC` boundary issue.
