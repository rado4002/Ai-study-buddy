# Human Review Implementation Plan

## Why Step 32 Exists

Step 32 converts the completed zero-coverage `MISSING_KEY_CONCEPT` human review into a precise implementation plan.

This is still a planning gate. It prepares patch preview files and a Step 33 checklist, but does not apply dataset, alias, evaluator, UI, RAG, LLM, prompt, quiz, correction, or database changes.

## Validation Result

The human decision validator was re-run before planning:

```text
total rows: 29
valid decisions: 29
completion rate: 100%
approved label changes: 9
approved metadata changes: 5
approved alias changes: 1
blocked or unclear decisions: 14
safe to proceed: yes, planning only
```

## Planning Outputs

Generated folder:

```text
training/answer_evaluation/analysis/human_review_zero_coverage_mkc_implementation_plan/
```

Generated files:

- `approved_label_patch_preview.csv`
- `approved_metadata_patch_preview.csv`
- `approved_alias_patch_preview.csv`
- `deferred_decisions.csv`
- `implementation_plan_summary.csv`
- `proposed_next_step_checklist.md`

## Approved Changes Summary

Safe preview counts:

```text
safe label changes: 9
safe metadata changes: 5
safe alias changes: 1
```

The label and metadata previews are dataset-only candidates for a future versioned dataset. The alias preview is production-code-sensitive and should be handled separately after dataset changes are reviewed.

No score changes are proposed because the human review did not explicitly approve score changes.

## Deferred Decisions Summary

Deferred rows:

```text
14
```

These rows remain unchanged because they are medium-confidence, marked for classifier planning, or otherwise not safe to apply in this step.

Deferred rows must not be inferred, upgraded, or converted into metadata, alias, or label changes without a separate review.

## Files That Would Change In Step 33

If Step 33 is approved, expected changes should be limited to:

- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`
- `docs/answer_evaluation_human_review_implementation_results.md`

If alias work is approved separately after dataset changes, the separate alias step may touch:

- `services/answer_evaluation/concept_coverage.py`

## Files That Must Not Change In Step 32

Step 32 must not change:

- `training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv`
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`
- `services/answer_evaluation/concept_coverage.py`
- `services/answer_evaluation/hybrid_evaluator.py`
- `app.py`
- `prompts.py`
- `database.py`
- Streamlit UI, quiz, correction, LLM, RAG, or prompt behavior

## Risks

- Label changes alter benchmark distribution, so Step 33 must create a new dataset version instead of overwriting v2.
- Metadata changes can improve concept coverage but may overfit if expanded beyond approved fields.
- Alias changes are production evaluator changes and can broaden concept matching across unrelated rows.
- The 14 deferred rows should stay out of implementation because they are not high-confidence safe-to-apply changes.

## Rollback Strategy

Rollback remains simple if Step 33 creates only a new dataset version:

1. Keep `cs_short_answer_dataset_v2.csv` unchanged.
2. Generate any reviewed dataset as `cs_short_answer_dataset_v3.csv`.
3. Keep before/after documentation tied to the Step 32 patch previews.
4. Revert by selecting v2 as the active evaluation dataset and ignoring v3.
5. Handle alias changes in a separate commit or step so they can be reverted independently.

## Recommendation For Step 33

Recommended next step:

```text
Step 33A: apply safe approved label/metadata changes to a new dataset version only.
```

Reason:

All approved label and metadata patch previews are safe to apply, and there are no blocked label or metadata changes in the Step 32 preview. The single safe alias preview should be deferred to a separate alias-specific step after the dataset version is created and evaluated.

Secondary follow-up:

```text
Step 33B: apply safe alias update separately after dataset changes.
```

This keeps dataset cleanup and production concept matching changes reviewable and reversible.
