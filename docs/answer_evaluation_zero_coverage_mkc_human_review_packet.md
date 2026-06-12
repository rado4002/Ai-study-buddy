# Zero-Coverage MISSING_KEY_CONCEPT Human Review Packet

## Why Step 30 Was Needed

Step 29 showed that the remaining zero-coverage `MISSING_KEY_CONCEPT` rows cannot be fixed safely by evaluator-rule tuning alone.

All 29 targeted rows had zero detected concept coverage, so the next useful move is human review before encoding anything into metadata, aliases, or label policy.

## What Was Not Changed

This step did not change:

- evaluator logic
- thresholds
- aliases in `concept_coverage.py`
- dataset rows
- default policy
- UI or app code
- prompts or training code

The step only prepared review artifacts.

## Files Created

Review packet files:

- `human_review_packet.csv`
- `human_review_decision_template.csv`
- `human_review_guidelines.md`
- `human_review_summary.csv`
- `review_priority_list.csv`

Source review inputs:

- `zero_coverage_mkc_rows.csv`
- `zero_coverage_mkc_diagnosis.csv`
- `proposed_key_concept_metadata_updates.csv`
- `proposed_alias_candidates.csv`
- `dataset_label_review_candidates.csv`

## How To Use The Decision Template

Open `human_review_decision_template.csv` and fill one row per case.

Use the following fields:

- `human_decision`: the final reviewer decision
- `reviewed_label`: the approved label
- `approved_key_concepts`: revised concept wording, if needed
- `approved_missing_concepts`: revised missing concepts, if needed
- `approved_aliases`: approved aliases, if any
- `reviewer_notes`: rationale
- `confidence`: `high`, `medium`, or `low`

The template starts empty on purpose so the reviewer can fill it manually.

## Decision Guidelines

Use `MISSING_KEY_CONCEPT` when the answer is related and contains some correct idea, but misses an essential concept needed for a complete answer.

Use `INCORRECT` when the answer is wrong, too vague, or does not contain enough usable concept evidence.

Use `PARTIALLY_CORRECT` when the answer contains a meaningful correct portion but is incomplete or shallow without clearly missing a named key concept.

Use `improve key concepts only` when the row label seems correct but the `key_concepts` field is too narrow, vague, or misaligned with the reference answer.

Use `add alias only` when the student answer uses a valid reusable synonym that the current concept matcher does not recognize.

Use `leave as known limitation` when the row is hard to fix safely without making the evaluator overfit.

Use `mark for classifier later` when a learned semantic model would be needed to judge the row reliably.

## Review Priority Summary

High priority rows are the ones with a low-risk metadata or alias proposal already attached.

Medium priority rows are semantically related but still ambiguous.

Low priority rows are likely classifier-needed or have no usable concept signal.

The packet summary also records:

- total rows prepared
- diagnosis counts
- metadata proposal count
- alias proposal count
- label review count
- likely classifier count
- rows with no safe automatic fix

## What Should Happen After Human Review

After review, the owner should:

1. Approve only the low-risk metadata or alias changes that are clearly reusable.
2. Relabel only the rows that are clearly wrong or too vague.
3. Keep ambiguous rows unchanged until there is a separate, explicit dataset update.
4. Re-run evaluation only after the approved changes are translated into the dataset or metadata.

## Why Automatic Changes Are Risky

Several rows have zero concept coverage and still look semantically related. An automatic alias or metadata edit can create false evidence and push the evaluator toward overfitting the benchmark rows.
