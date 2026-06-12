# Human Review Guidelines

Use this packet to decide how each zero-coverage `MISSING_KEY_CONCEPT` row should be handled.

## Decision Rules

### `MISSING_KEY_CONCEPT`
Use this when the answer is related and contains some correct idea, but misses an essential concept needed for a complete answer.

### `INCORRECT`
Use this when the answer is wrong, too vague, or does not contain enough usable concept evidence.

### `PARTIALLY_CORRECT`
Use this when the answer contains a meaningful correct portion but is incomplete or shallow without clearly missing a named key concept.

### Improve key concepts only
Use this when the row label seems correct but the `key_concepts` field is too narrow, vague, or misaligned with the reference answer.

### Add alias only
Use this when the student answer uses a valid reusable synonym that the current concept matcher does not recognize.

### Leave as known limitation
Use this when the row is hard to fix safely without making the evaluator overfit.

### Mark for classifier later
Use this when a learned semantic model would be needed to judge the row reliably.

## How to use the decision template

Fill one row per reviewed example in `human_review_decision_template.csv`.

Use:

- `human_decision` for the final choice
- `reviewed_label` for the label you approve
- `approved_key_concepts` for any revised concept wording
- `approved_missing_concepts` for any revised missing concept wording
- `approved_aliases` for any alias you approve
- `reviewer_notes` for the rationale
- `confidence` for `high`, `medium`, or `low`

## Review priorities

High priority rows are the ones where a low-risk metadata or alias change already exists.

Medium priority rows are semantically related but still ambiguous.

Low priority rows are likely classifier-needed or have no usable concept signal.

## What should happen after review

After human review:

1. Apply only the low-risk label or metadata changes that the reviewer approves.
2. Keep ambiguous rows unchanged until a separate dataset update is approved.
3. Do not expand aliases broadly unless the reviewer confirms they are reusable.
4. Re-run the evaluator only after the review decisions are translated into an approved dataset or metadata update.

## Why automatic changes are risky

Automatic metadata or alias changes can overfit the benchmark rows. In this packet, several rows have zero concept coverage, so a wrong alias or metadata edit would create false evidence instead of fixing the boundary.
