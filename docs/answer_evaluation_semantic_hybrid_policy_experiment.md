# Semantic-Hybrid Policy Experiment

## Purpose

Step 19 tested semantic-assisted arbitration policies instead of guessing one more hybrid rule change.

The Step 18A hybrid improved misconception diagnosis, but it still downgraded too many correct answers and over-predicted `MISSING_KEY_CONCEPT`. The experiment compared candidate policies side by side on the same reviewed dataset before changing the default evaluator behavior.

No UI, RAG, LLM, quiz, correction, database, dataset row, training, fine-tuning, lexical baseline, or semantic baseline behavior changed.

## Dataset

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
total rows: 240
labels: 40 examples per label
```

## Policies Tested

```text
current_hybrid_v2
semantic_correct_guard
conservative_missing_concept
semantic_offtopic_guard
misconception_first_guarded
combined_semantic_hybrid
```

Policy intent:

- `current_hybrid_v2`: Step 18A behavior, used as the control.
- `semantic_correct_guard`: protects high-confidence semantic correct paraphrases from being downgraded.
- `conservative_missing_concept`: makes missing-concept diagnosis harder to trigger.
- `semantic_offtopic_guard`: uses semantic and concept evidence to keep unrelated answers off-topic.
- `misconception_first_guarded`: preserves high-confidence misconception detection before other positive labels.
- `combined_semantic_hybrid`: combines off-topic protection, high-confidence misconception detection, semantic correct protection, and conservative missing-concept logic.

## Policy Results

```text
policy,accuracy,CORRECT_F1,PARTIALLY_CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,INCORRECT_F1,OFF_TOPIC_F1
current_hybrid_v2,0.383,0.222,0.200,0.111,0.596,0.415,0.607
semantic_correct_guard,0.425,0.533,0.214,0.101,0.596,0.415,0.607
conservative_missing_concept,0.392,0.222,0.250,0.103,0.596,0.415,0.607
semantic_offtopic_guard,0.379,0.222,0.200,0.111,0.596,0.383,0.597
misconception_first_guarded,0.396,0.222,0.200,0.111,0.667,0.415,0.622
combined_semantic_hybrid,0.438,0.533,0.211,0.103,0.667,0.392,0.625
```

Focused error summary:

```text
policy,false_MISSING_KEY_CONCEPT,correct_answers_downgraded,missed_MISCONCEPTION,off_topic_not_detected
current_hybrid_v2,45,35,23,3
semantic_correct_guard,35,24,23,3
conservative_missing_concept,34,35,23,3
semantic_offtopic_guard,45,35,23,0
misconception_first_guarded,45,35,20,3
combined_semantic_hybrid,34,24,20,0
```

CSV outputs:

```text
training/answer_evaluation/analysis/hybrid_policy_comparison.csv
training/answer_evaluation/analysis/hybrid_policy_error_summary.csv
```

## Best Policy

`combined_semantic_hybrid` was selected as the default policy.

It won because it had the best balance across the selection criteria:

- accuracy improved from `0.383` to `0.438`
- false `MISSING_KEY_CONCEPT` predictions dropped from `45` to `34`
- correct answers downgraded dropped from `35` to `24`
- missed `MISCONCEPTION` rows dropped from `23` to `20`
- off-topic misses dropped from `3` to `0`
- `MISCONCEPTION` F1 improved from `0.596` to `0.667`
- `MISSING_KEY_CONCEPT` F1 stayed above zero
- trace output remains explainable

## Before And After

Before Step 19, Step 18A hybrid:

```text
accuracy: 0.383
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.596
INCORRECT F1: 0.415
OFF_TOPIC F1: 0.607
```

After selecting `combined_semantic_hybrid`:

```text
accuracy: 0.438
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.211
MISSING_KEY_CONCEPT F1: 0.103
MISCONCEPTION F1: 0.667
INCORRECT F1: 0.392
OFF_TOPIC F1: 0.625
```

Baseline comparison after selection:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.438
```

The selected hybrid is now stronger than the semantic baseline overall while still detecting `MISSING_KEY_CONCEPT` and `MISCONCEPTION` above zero.

## Trace Changes

`evaluate_with_trace(...)` now includes:

- policy name
- lexical similarity
- semantic similarity when available
- semantic baseline label when available
- concept coverage ratio
- present concepts
- missing concepts
- misconception result
- final decision rule fired
- final label
- decision explanation

The audit script exports these fields, so future diagnostics can inspect semantic arbitration directly.

## Tradeoffs

The selected policy is better balanced, but not perfect.

Remaining tradeoffs:

- `MISSING_KEY_CONCEPT` F1 decreased slightly from `0.111` to `0.103`.
- `INCORRECT` F1 decreased from `0.415` to `0.392`.
- `OFF_TOPIC` recall is strong, but false `OFF_TOPIC` predictions remain high for related incomplete answers.
- `PARTIALLY_CORRECT` remains weak.
- The policy depends on a local semantic model being available for the full selected behavior.

## Recommendation For Step 20

Step 20 should analyze the selected `combined_semantic_hybrid` errors rather than adding more rules immediately.

Recommended next step:

```text
Step 20: audit selected semantic-hybrid errors and decide whether remaining failures are rule-fixable, require dataset review, or need classifier features.
```

Do not integrate into the UI yet. The evaluator is stronger than the semantic baseline on this dataset, but the remaining `MISSING_KEY_CONCEPT`, `PARTIALLY_CORRECT`, and false `OFF_TOPIC` errors need another diagnostic pass before user-facing integration.
