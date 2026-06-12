# Benchmark Freeze Decision Gate

## Purpose Of Step 34B

Step 34B decides whether `cs_short_answer_dataset_v3.csv` can be frozen as the benchmark now, or whether freezing must wait.

This is a decision gate only. It does not modify datasets, evaluator logic, aliases, thresholds, UI, RAG, LLM, quiz, correction, prompts, or database code.

## Files Inspected

- `TASKS.md`
- `WORKFLOW.md`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/dataset_integrity.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/class_balance_comparison.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/evaluator_metrics_comparison.csv`
- `training/answer_evaluation/analysis/dataset_v3_vs_v2_evaluation/label_changed_rows_analysis.csv`
- `services/answer_evaluation/similarity_evaluator.py`
- `training/answer_evaluation/compare_baselines.py`
- `training/answer_evaluation/compare_evaluators.py`

## Semantic Evaluation Availability

```text
semantic available: true
semantic model: all-MiniLM-L6-v2
semantic metrics produced: true
```

Semantic metrics were produced.

Availability note:

```text
Semantic evaluation can run from locally available model files.
```

## v3 Class-Balance Interpretation

v3 changed class balance because 9 reviewed rows moved from `MISSING_KEY_CONCEPT` to `INCORRECT`.

```text
v3 balanced 40 each: false
v3 class count range: 18
```

This is a dataset-shape change caused by human label cleanup. It is not automatically a dataset-quality failure, but it must be documented before freezing.

## Relabeled Row OFF_TOPIC Interpretation

```text
label changes matching new label: 9 of 9
OFF_TOPIC predictions after relabel: 0 of 9
```

Semantic-enabled hybrid evaluation now matches all 9 reviewed relabeled rows. The prior fallback-only `OFF_TOPIC` issue is therefore an evaluator-environment limitation, not evidence that the v3 labels are unsafe.

## Dataset Quality Versus Evaluator Limitation

Primary issue type:

```text
mainly_evaluator_limitation_with_documented_dataset_imbalance
```

v3 improves benchmark trustworthiness by applying human-approved label and metadata cleanup. Semantic-enabled evaluation is available, so the remaining concern is the documented class imbalance introduced by label cleanup.

## Final Freeze Decision

```text
freeze_v3_now_with_documented_limitations
```

Rationale:

```text
Semantic evaluation is available, integrity checks pass, v3 reflects approved human dataset cleanup, and remaining class-balance and OFF_TOPIC-boundary issues can be documented as known limitations.
```

## Recommendation For Step 35

```text
Freeze v3 as the reviewed benchmark with documented limitations and keep v2 as rollback baseline.
```
