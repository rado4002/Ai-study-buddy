# Hybrid Decision Trace Audit

## Purpose

This audit explains why the refined `HybridAnswerEvaluator` still underperforms the semantic baseline overall before changing more rules or starting classifier work.

The goal is diagnostic. The audit traces each row in `cs_short_answer_dataset_v2.csv`, records which decision rule fired, and separates likely rule-fixable issues from cases that probably need classifier support or dataset review.

No evaluator behavior, dataset rows, UI, RAG, LLM, quiz, correction, or database behavior changed during this audit.

## Current Metrics

Dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Refined hybrid metrics:

```text
accuracy: 0.300
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.105
MISCONCEPTION F1: 0.222
INCORRECT F1: 0.354
OFF_TOPIC F1: 0.597
```

Confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,5,4,23,0,8,0
PARTIALLY_CORRECT,0,6,9,0,21,4
MISSING_KEY_CONCEPT,0,2,5,0,24,9
MISCONCEPTION,0,4,11,5,20,0
INCORRECT,0,4,7,0,28,1
OFF_TOPIC,0,0,0,0,17,23
```

## Audit Outputs

The audit generated:

```text
training/answer_evaluation/analysis/hybrid_decision_trace_v2.csv
training/answer_evaluation/analysis/hybrid_errors_v2.csv
training/answer_evaluation/analysis/false_missing_key_concept_predictions.csv
training/answer_evaluation/analysis/missed_missing_key_concept_rows.csv
training/answer_evaluation/analysis/false_misconception_predictions.csv
training/answer_evaluation/analysis/missed_misconception_rows.csv
training/answer_evaluation/analysis/correct_answers_downgraded.csv
training/answer_evaluation/analysis/off_topic_not_detected.csv
```

Output counts:

```text
hybrid_decision_trace_v2.csv: 240
hybrid_errors_v2.csv: 168
false_missing_key_concept_predictions.csv: 50
missed_missing_key_concept_rows.csv: 35
false_misconception_predictions.csv: 0
missed_misconception_rows.csv: 35
correct_answers_downgraded.csv: 35
off_topic_not_detected.csv: 17
```

## Decision Rule Breakdown

```text
rule,total_predictions,correct_predictions,false_positives,most_common_expected_labels_when_wrong
OFF_TOPIC,37,23,14,MISSING_KEY_CONCEPT:9; PARTIALLY_CORRECT:4; INCORRECT:1
CORRECT,5,5,0,none
MISCONCEPTION,5,5,0,none
MISSING_KEY_CONCEPT,55,5,50,CORRECT:23; MISCONCEPTION:11; PARTIALLY_CORRECT:9; INCORRECT:7
PARTIALLY_CORRECT,20,6,14,CORRECT:4; INCORRECT:4; MISCONCEPTION:4; MISSING_KEY_CONCEPT:2
INCORRECT,118,28,90,MISSING_KEY_CONCEPT:24; PARTIALLY_CORRECT:21; MISCONCEPTION:20; OFF_TOPIC:17; CORRECT:8
```

Rule-level observations:

- `CORRECT` and `MISCONCEPTION` are high precision but fire rarely.
- `MISSING_KEY_CONCEPT` is the biggest false-positive source.
- `INCORRECT` is the biggest catch-all error source.
- `OFF_TOPIC` improved after Step 16 but still misses 17 off-topic rows.

## Biggest Failure Modes

### False MISSING_KEY_CONCEPT Predictions

Count:

```text
50
```

Most common expected labels:

```text
CORRECT: 23
MISCONCEPTION: 11
PARTIALLY_CORRECT: 9
INCORRECT: 7
```

This is the biggest false-positive source. The rule fires when at least one concept is present and at least one is missing, but the concept matcher is too literal and the key concept lists are sometimes too strict. Correct paraphrases often mention the right idea without matching enough exact concept phrases.

### Missed MISSING_KEY_CONCEPT Rows

Count:

```text
35
```

Predicted labels:

```text
INCORRECT: 24
OFF_TOPIC: 9
PARTIALLY_CORRECT: 2
```

The hybrid often misses missing-concept rows because no expected concept phrase is detected. That means the row looks unsupported or weak to the rules even when it is educationally related.

### Missed MISCONCEPTION Rows

Count:

```text
35
```

Predicted labels:

```text
INCORRECT: 20
MISSING_KEY_CONCEPT: 11
PARTIALLY_CORRECT: 4
```

There were no false misconception predictions, but recall is low. The rule set is conservative and too small. When a known misconception pattern matches, it is reliable. Most misconception rows simply do not match an available pattern.

### Correct Answers Downgraded

Count:

```text
35
```

Predicted labels:

```text
MISSING_KEY_CONCEPT: 23
INCORRECT: 8
PARTIALLY_CORRECT: 4
```

This is mainly a concept matching issue. Correct paraphrases are being penalized because the concept checker expects exact or near-exact phrases.

### Off-Topic Answers Not Detected

Count:

```text
17
```

Predicted labels:

```text
INCORRECT: 17
```

The off-topic rule only fires at very low similarity. Some unrelated answers have enough lexical overlap or generic wording to avoid the off-topic threshold and fall into `INCORRECT`.

### Incorrect Answers Confused With Partial Or Missing Concept

Incorrect rows were misclassified as:

```text
MISSING_KEY_CONCEPT: 7
PARTIALLY_CORRECT: 4
OFF_TOPIC: 1
```

This indicates that weak concept hits can make an incorrect answer appear more educationally related than it is.

## Root Cause Diagnosis

Root cause buckets:

```text
concept aliases missing: high impact
concept matching too literal: high impact
expected key_concepts too strict: high impact
misconception rules too small: high impact
misconception rules too broad: low impact
similarity threshold/relatedness issue: medium impact
correct paraphrase not covered by concept matcher: high impact
off-topic separation too weak: medium impact
label boundary issue in dataset: medium impact
possible dataset row needing review: medium impact
```

The dominant issue is not that the hybrid idea is wrong. The dominant issue is that first-pass concept matching and misconception patterns are too shallow for the dataset variety.

## Rule-Fixable Vs Classifier-Needed

```text
failure_mode,examples_count,likely_cause,rule_fixable,needs_classifier,recommended_action
False MISSING_KEY_CONCEPT predictions,50,Concept aliases missing and key concepts too strict,partly,yes eventually,Add aliases and soften concept coverage with semantic support
Missed MISSING_KEY_CONCEPT rows,35,Related answers have no exact concept phrase match,partly,yes eventually,Add aliases and use semantic concept matching later
Missed MISCONCEPTION rows,35,Misconception pattern library too small,yes initially,yes later,Expand misconception patterns from missed rows
Correct answers downgraded,35,Correct paraphrases not covered by concept matcher,partly,yes,Add aliases and protect semantic high-confidence correct answers
Off-topic answers not detected,17,Off-topic separation uses lexical similarity only,partly,possibly,Use semantic similarity when available and inspect generic-overlap cases
Incorrect confused with partial or missing concept,12,Weak concept hits treated as understanding,partly,possibly,Require stronger concept evidence or multiple signals
```

## Next-Path Decision

Recommended next step:

```text
Step 18A: targeted hybrid-v2 refinement
```

Evidence:

- The largest false-positive source is `MISSING_KEY_CONCEPT`, with 50 errors.
- Many of those are correct or partial answers downgraded by strict concept matching.
- `MISCONCEPTION` has zero false positives and 35 false negatives, so the rule family is precise but incomplete.
- The biggest issues are aliases, concept matching, pattern coverage, and off-topic separation.

This is mostly rule-fixable in the next short step. A classifier is not the immediate next move because the audit identifies concrete rule gaps that can be improved without training.

However, classifier support is likely needed later. Several failure types involve paraphrase understanding and label boundaries that keyword rules will not fully solve.

Alternative paths:

- Step 18B, embedding-classifier design, should come after one more targeted hybrid refinement unless the next audit still shows broad semantic errors.
- Step 18C, dataset review, should be done selectively for ambiguous rows discovered during refinement, not as the main next step.

## Final Conclusion

The hybrid evaluator should be refined further, not replaced yet.

It should also not be used as a UI-facing evaluator yet. The evidence supports one more targeted hybrid-v2 refinement focused on:

- concept aliases
- semantic or alias-assisted concept coverage
- broader misconception patterns
- stronger off-topic separation

The hybrid evaluator is useful as a diagnostic baseline and future classifier feature source. It is not yet strong enough to replace the semantic baseline for general answer evaluation.
