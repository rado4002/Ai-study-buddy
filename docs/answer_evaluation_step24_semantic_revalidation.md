# Step 24 Semantic Revalidation

## Purpose

Step 26 reran the existing Step 24 correct-preserving `OFF_TOPIC` candidates after Step 25 restored semantic-enabled evaluation.

This was a revalidation step, not a new experiment. No new policies, aliases, misconception patterns, thresholds, dataset rows, UI behavior, quiz behavior, correction behavior, prompts, LLM, RAG, database behavior, training, or fine-tuning were added.

## Why Revalidation Was Needed

Step 24 originally ran while `sentence_transformers` could not import because the active environment had a broken `httpx` install. Those results were fallback-only and were documented as non-promotional.

Step 25 repaired the semantic environment, so the existing Step 24 candidates could be rerun under the same semantic-enabled conditions as the official baseline.

## Semantic Validation

Command:

```text
python training/answer_evaluation/check_semantic_baseline.py
```

Result:

```text
Python executable: C:\Users\LEGION\miniconda31\python.exe
sentence-transformers import: ok
sentence-transformers version: 5.5.1
Model load: ok
Encoding test: ok
Cosine similarity: 0.16447227543522283
```

The revalidation used semantic embeddings, not fallback-only scoring. The audit trace also showed populated semantic fields, for example `semantic_similarity: 0.8437`.

## Candidates Rerun

Scripts:

```text
python training/answer_evaluation/analyze_offtopic_candidate_regressions.py
python training/answer_evaluation/compare_correct_preserving_offtopic_policies.py
```

Existing candidates only:

```text
current_best_control
best_offtopic_candidate_replay
correct_guard_then_offtopic_relaxation
semantic_correct_margin_guard
concept_supported_correct_guard
correct_preserving_offtopic_combined
```

## Delta Analysis

Output files:

```text
training/answer_evaluation/analysis/offtopic_candidate_delta_analysis.csv
training/answer_evaluation/analysis/offtopic_rescued_related_answers.csv
training/answer_evaluation/analysis/offtopic_correct_regressions.csv
training/answer_evaluation/analysis/offtopic_candidate_tradeoff_summary.csv
```

Tradeoff summary:

```text
candidate,changed_rows,improvements,regressions,changed_errors,offtopic_rescue_tradeoffs,rescued_related_answers,correct_regressions
off_topic_combined_guard_v2,38,6,3,0,29,35,2
off_topic_concept_overlap_guard_v2,37,6,2,0,29,35,2
off_topic_related_fallback_incorrect_v2,37,6,2,0,29,35,2
off_topic_semantic_margin_guard_v2,37,6,2,0,29,35,2
off_topic_strict_unrelated_v2,37,6,2,0,29,35,2
```

The Step 23-style OFF_TOPIC candidates still rescued many related answers from false `OFF_TOPIC`, but they retained direct `CORRECT` regressions. That confirmed why Step 24 needed correct-preserving arbitration.

## Semantic-Enabled Comparison

Output files:

```text
training/answer_evaluation/analysis/correct_preserving_offtopic_policy_comparison.csv
training/answer_evaluation/analysis/correct_preserving_offtopic_error_summary.csv
```

Comparison table:

```text
candidate,accuracy,total_errors,CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,OFF_TOPIC_F1,false_OFF_TOPIC_related,CORRECT_regressions,CORRECT_downgraded
current_best_control,0.504,119,0.533,0.111,0.947,0.625,48,0,24
best_offtopic_candidate_replay,0.521,115,0.483,0.108,0.947,0.860,13,2,26
correct_guard_then_offtopic_relaxation,0.546,109,0.684,0.125,0.857,0.860,13,0,14
semantic_correct_margin_guard,0.575,102,0.737,0.097,0.947,0.860,13,0,12
concept_supported_correct_guard,0.554,107,0.657,0.121,0.947,0.860,13,0,18
correct_preserving_offtopic_combined,0.567,104,0.743,0.125,0.947,0.851,14,0,14
```

## Promotion Gates

Hard gates:

```text
semantic validation succeeded
accuracy >= 0.504
CORRECT F1 >= 0.533 or no meaningful CORRECT regression
MISCONCEPTION F1 >= 0.90
MISSING_KEY_CONCEPT F1 > 0.000
OFF_TOPIC F1 does not collapse
total errors <= 119
false OFF_TOPIC related-answer count improves meaningfully
candidate behavior is based on semantic-enabled run
```

Gate result:

`semantic_correct_margin_guard` passed all gates:

```text
accuracy: 0.575
total errors: 102
CORRECT F1: 0.737
MISSING_KEY_CONCEPT F1: 0.097
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.860
false OFF_TOPIC related answers: 13
correct regressions: 0
correct answers downgraded: 12
```

`correct_preserving_offtopic_combined` also performed strongly, but `semantic_correct_margin_guard` had better accuracy, fewer total errors, and fewer correct-answer downgrades.

## Default Policy Decision

The default hybrid evaluator policy changed from:

```text
misconception_pattern_expansion_v2
```

to:

```text
semantic_correct_margin_guard
```

The previous default remains available explicitly as `misconception_pattern_expansion_v2`.

## Final Official Metrics

Command:

```text
python training/answer_evaluation/compare_evaluators.py
```

Final semantic-enabled metrics:

```text
lexical accuracy: 0.308
semantic accuracy: 0.408
hybrid accuracy: 0.575
```

Hybrid F1:

```text
CORRECT: 0.737
PARTIALLY_CORRECT: 0.281
MISSING_KEY_CONCEPT: 0.097
MISCONCEPTION: 0.947
INCORRECT: 0.397
OFF_TOPIC: 0.860
```

Hybrid confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,28,3,6,0,3,0
PARTIALLY_CORRECT,6,8,6,0,17,3
MISSING_KEY_CONCEPT,2,2,3,0,29,4
MISCONCEPTION,0,0,0,36,4,0
INCORRECT,0,4,7,0,23,6
OFF_TOPIC,0,0,0,0,0,40
```

Audit trace confirmed the promoted default:

```text
policy_name: semantic_correct_margin_guard
```

## Before And After

Official baseline before promotion:

```text
policy: misconception_pattern_expansion_v2
accuracy: 0.504
total errors: 119
CORRECT F1: 0.533
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.625
false OFF_TOPIC related answers: 48
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
correct regressions: 0
correct answers downgraded: 24
```

Official baseline after promotion:

```text
policy: semantic_correct_margin_guard
accuracy: 0.575
total errors: 102
CORRECT F1: 0.737
MISSING_KEY_CONCEPT F1: 0.097
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.860
false OFF_TOPIC related answers: 13
MISSING_KEY_CONCEPT -> OFF_TOPIC: 4
PARTIALLY_CORRECT -> OFF_TOPIC: 3
correct regressions: 0
correct answers downgraded: 12
```

## Remaining Weakness

The main remaining weakness is no longer the `OFF_TOPIC` boundary. The largest residual confusion is now middle-label separation:

```text
MISSING_KEY_CONCEPT -> INCORRECT: 29
PARTIALLY_CORRECT -> INCORRECT: 17
INCORRECT -> MISSING_KEY_CONCEPT: 7
```

`MISSING_KEY_CONCEPT` F1 stayed above zero but dropped from `0.111` to `0.097`, so future work should treat that as a constraint.

## Recommendation

Step 27 should pause OFF_TOPIC-specific policy work and focus on the residual `MISSING_KEY_CONCEPT`, `PARTIALLY_CORRECT`, and `INCORRECT` boundaries using the promoted semantic-enabled default as the baseline.

Do not add more OFF_TOPIC arbitration complexity unless new evidence shows regressions in the promoted default.
