# Selected Hybrid Error Triage

## Purpose

Step 21 diagnoses the remaining failures from the selected `combined_semantic_hybrid` evaluator before changing rules or starting classifier work.

This is an analysis step only. No UI, quiz, correction, prompts, LLM, RAG, database, dataset rows, evaluator thresholds, aliases, rules, training, or default policy changed.

## Current Best Baseline

Dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Current evaluator results:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.438
Selected hybrid policy: combined_semantic_hybrid
```

Hybrid F1:

```text
CORRECT: 0.533
PARTIALLY_CORRECT: 0.211
MISSING_KEY_CONCEPT: 0.103
MISCONCEPTION: 0.667
INCORRECT: 0.392
OFF_TOPIC: 0.625
```

## Current Weak Labels

`PARTIALLY_CORRECT` remains weak at `0.211` F1. The triage shows many partial answers are pushed into `OFF_TOPIC`, `INCORRECT`, or `MISSING_KEY_CONCEPT`, which means the evaluator still struggles with middle-quality answers.

`MISSING_KEY_CONCEPT` remains weak at `0.103` F1. Missing-concept rows are often predicted as `OFF_TOPIC` or `INCORRECT` because concept coverage is zero or too low.

`OFF_TOPIC` has decent F1 at `0.625` and perfect recall on true off-topic rows, but it over-fires on related answers. The selected policy detected all true `OFF_TOPIC` rows, but produced 48 false off-topic predictions.

Correct-answer downgrades remain, but are smaller than before Step 19: 24 correct answers are still predicted as another label.

## Triage Outputs

Created output folder:

```text
training/answer_evaluation/analysis/selected_hybrid_triage/
```

CSV outputs:

```text
selected_hybrid_predictions.csv: 240 rows
selected_hybrid_errors.csv: 135 rows
boundary_confusions.csv: 98 rows
false_offtopic_related_answers.csv: 48 rows
missing_concept_failures.csv: 70 rows
partial_correct_failures.csv: 45 rows
correct_paraphrase_failures.csv: 24 rows
triage_action_candidates.csv: 135 rows
```

## Triage Results

Overall:

```text
total rows: 240
total errors: 135
accuracy: 0.438
```

Top confused label pairs:

```text
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
CORRECT -> MISSING_KEY_CONCEPT: 14
MISSING_KEY_CONCEPT -> INCORRECT: 13
MISCONCEPTION -> INCORRECT: 12
INCORRECT -> OFF_TOPIC: 10
PARTIALLY_CORRECT -> INCORRECT: 10
INCORRECT -> MISSING_KEY_CONCEPT: 7
PARTIALLY_CORRECT -> MISSING_KEY_CONCEPT: 7
MISCONCEPTION -> MISSING_KEY_CONCEPT: 6
```

Focused counts:

```text
false OFF_TOPIC related answers: 48
missing concept failures: 70
partial correct failures: 45
correct paraphrase failures: 24
```

Cause category counts:

```text
off_topic_guard_too_aggressive: 48
missing_concept_logic_too_aggressive: 28
misconception_pattern_gap: 19
concept_alias_gap: 17
partial_incorrect_boundary_ambiguous: 10
semantic_guard_too_strong: 7
semantic_signal_insufficient: 5
partial_missing_boundary_ambiguous: 1
```

## Root Cause Analysis

The largest cause is `off_topic_guard_too_aggressive` with 48 errors. These are not true off-topic failures. They are related answers that did not pass enough lexical, semantic, or concept evidence to stay in a learning-diagnosis label.

Example pattern:

```text
expected: CORRECT or PARTIALLY_CORRECT or MISSING_KEY_CONCEPT
predicted: OFF_TOPIC
evidence: low lexical similarity, medium semantic similarity, weak or zero concept coverage
```

The second-largest cause is `missing_concept_logic_too_aggressive` with 28 errors. The evaluator predicts `MISSING_KEY_CONCEPT` when weak concept overlap should not be enough to claim a central concept is missing.

The third-largest cause is `misconception_pattern_gap` with 19 errors. Misconception precision is high, but there are still rows with wrong mental models that no current pattern detects.

`concept_alias_gap` has 17 errors. These are often correct, partial, or missing-concept answers that use reasonable wording not matched by the concept coverage layer.

The boundary causes are smaller but still important:

```text
partial_incorrect_boundary_ambiguous: 10
partial_missing_boundary_ambiguous: 1
```

These suggest some dataset labels or expected concept metadata may need review, but dataset review is not the dominant cause.

## Rule-Fixable Vs Dataset-Review Vs Classifier-Needed

| Cause category | Count | Example topics | Likely fix | Recommended path |
|---|---:|---|---|---|
| off_topic_guard_too_aggressive | 48 | Binary Search, Inheritance, Encapsulation | Relax off-topic guard for related answers with medium semantic similarity or topic evidence | Step 22A |
| missing_concept_logic_too_aggressive | 28 | Graph, Variable, Recursion | Require stronger evidence before predicting missing key concept | Step 22A |
| misconception_pattern_gap | 19 | Tree, Graph, Sorting | Add high-confidence reusable misconception patterns | Step 22A |
| concept_alias_gap | 17 | Sorting, Queue, Class/Object | Add reusable aliases or semantic concept matching | Step 22A |
| partial_incorrect_boundary_ambiguous | 10 | Queue, Recursion, Loop | Review partial vs incorrect boundary examples | Step 22B |
| semantic_guard_too_strong | 7 | Stack, Queue, Primary Key | Limit semantic promotion when concept evidence is weak | Step 22A |
| semantic_signal_insufficient | 5 | Function, Class/Object, Tree | Use richer hybrid trace features or classifier later | Step 22C |
| partial_missing_boundary_ambiguous | 1 | Database Table | Review partial vs missing-key concept boundary | Step 22B |

Bucket counts:

```text
rule-fixable: 119
dataset-review: 11
classifier-needed: 5
```

## Step 22 Decision

Recommended next step:

```text
Step 22A: targeted hybrid refinement
```

Reason:

Most errors are rule-fixable. The dominant causes are off-topic guard behavior, missing-concept rule precision, misconception pattern gaps, and concept alias gaps. These are concrete evaluator issues that should be addressed before dataset cleanup or classifier design.

Dataset review is still useful, but it is not the immediate next path because only 11 errors were assigned to dataset-boundary categories.

Classifier planning is also reasonable later, but only 5 errors were primarily classified as requiring learned semantic patterns. The current evidence says rule-level cleanup should come first.

## Final Conclusion

The selected hybrid should be refined further before UI integration or classifier work.

The highest-value next changes should target:

- false `OFF_TOPIC` predictions for related incomplete answers
- overly aggressive `MISSING_KEY_CONCEPT` predictions
- reusable misconception pattern gaps
- concept alias or semantic concept coverage gaps

The evaluator is the current best baseline, but Step 21 shows it still needs one targeted refinement pass before it is reliable enough for user-facing answer evaluation.
