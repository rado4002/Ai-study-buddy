# Step 33 Proposed Checklist

- Create a new dataset version only; do not overwrite `cs_short_answer_dataset_v2.csv`.
- Apply only safe approved label and metadata changes from the Step 32 patch previews.
- Apply the alias update only if it remains safe, low risk, and separately approved for production code.
- Validate the new dataset schema before running evaluator comparisons.
- Rerun the evaluator against the reviewed dataset version.
- Compare v2 metrics against the reviewed dataset metrics.
- Document before/after row counts, label counts, and metric changes.
- Preserve rollback by keeping v2 unchanged and making v3 additive.

## Current Safe Patch Counts

- Safe label changes: 9
- Safe metadata changes: 5
- Safe alias changes: 1
- Deferred rows: 14
