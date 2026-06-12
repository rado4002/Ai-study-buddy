# Hybrid Evaluator Results

## Purpose

This document records Step 15 of the Student Answer Evaluation work: evaluating the first `HybridAnswerEvaluator` against the existing lexical and semantic baselines.

The purpose is not to tune thresholds or integrate the evaluator into the UI. The purpose is to check whether the hybrid approach can detect labels that similarity alone failed to detect, especially `MISSING_KEY_CONCEPT` and `MISCONCEPTION`.

## Dataset Summary

Dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Dataset properties:

- 240 reviewed Computer Science short-answer rows
- 21 topics
- 6 balanced labels
- 40 examples per label

Labels:

- `CORRECT`
- `PARTIALLY_CORRECT`
- `MISSING_KEY_CONCEPT`
- `MISCONCEPTION`
- `INCORRECT`
- `OFF_TOPIC`

## Lexical Baseline Results

Evaluator:

```text
SimilarityAnswerEvaluator(use_semantic_model=False)
```

Accuracy:

```text
0.308
```

Per-label metrics:

```text
label,precision,recall,f1
CORRECT,1.000,0.025,0.049
PARTIALLY_CORRECT,0.158,0.075,0.102
MISSING_KEY_CONCEPT,0.000,0.000,0.000
MISCONCEPTION,0.000,0.000,0.000
INCORRECT,0.248,0.825,0.382
OFF_TOPIC,0.425,0.925,0.583
```

## Semantic Baseline Results

Evaluator:

```text
SimilarityAnswerEvaluator(use_semantic_model=True)
```

Accuracy:

```text
0.408
```

Per-label metrics:

```text
label,precision,recall,f1
CORRECT,0.667,0.350,0.459
PARTIALLY_CORRECT,0.232,0.400,0.294
MISSING_KEY_CONCEPT,0.000,0.000,0.000
MISCONCEPTION,0.000,0.000,0.000
INCORRECT,0.337,0.700,0.455
OFF_TOPIC,0.597,1.000,0.748
```

## Hybrid Evaluator Results

Evaluator:

```text
HybridAnswerEvaluator
```

The hybrid evaluator used:

- lexical similarity from `SimilarityAnswerEvaluator(use_semantic_model=False)`
- per-row `key_concepts` from the dataset
- rule-based misconception patterns
- existing `FeedbackGenerator`

Accuracy:

```text
0.192
```

Per-label metrics:

```text
label,precision,recall,f1
CORRECT,1.000,0.050,0.095
PARTIALLY_CORRECT,0.375,0.075,0.125
MISSING_KEY_CONCEPT,0.131,0.475,0.205
MISCONCEPTION,1.000,0.125,0.222
INCORRECT,0.090,0.150,0.112
OFF_TOPIC,0.846,0.275,0.415
```

## Side-By-Side Comparison

```text
label,lexical_f1,semantic_f1,hybrid_f1
CORRECT,0.049,0.459,0.095
PARTIALLY_CORRECT,0.102,0.294,0.125
MISSING_KEY_CONCEPT,0.000,0.000,0.205
MISCONCEPTION,0.000,0.000,0.222
INCORRECT,0.382,0.455,0.112
OFF_TOPIC,0.583,0.748,0.415
```

Accuracy comparison:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.192
```

## Confusion Matrices

### Lexical

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,1,14,0,0,23,2
PARTIALLY_CORRECT,0,3,0,0,24,13
MISSING_KEY_CONCEPT,0,0,0,0,19,21
MISCONCEPTION,0,2,0,0,31,7
INCORRECT,0,0,0,0,33,7
OFF_TOPIC,0,0,0,0,3,37
```

### Semantic

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,14,22,0,0,4,0
PARTIALLY_CORRECT,3,16,0,0,12,9
MISSING_KEY_CONCEPT,1,11,0,0,20,8
MISCONCEPTION,3,17,0,0,19,1
INCORRECT,0,3,0,0,28,9
OFF_TOPIC,0,0,0,0,0,40
```

### Hybrid

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,2,3,34,0,1,0
PARTIALLY_CORRECT,0,3,27,0,10,0
MISSING_KEY_CONCEPT,0,1,19,0,19,1
MISCONCEPTION,0,1,29,5,5,0
INCORRECT,0,0,33,0,6,1
OFF_TOPIC,0,0,3,0,26,11
```

## Interpretation

The hybrid evaluator achieved the main diagnostic goal of this step: it moved `MISSING_KEY_CONCEPT` and `MISCONCEPTION` above zero F1.

Target-label improvements:

```text
MISSING_KEY_CONCEPT F1: 0.000 -> 0.205
MISCONCEPTION F1: 0.000 -> 0.222
```

This confirms that concept coverage and misconception rules can detect learning-diagnosis labels that pure similarity does not predict.

The tradeoff is significant. Hybrid accuracy dropped to `0.192`, below both lexical and semantic baselines. The confusion matrix shows why: many `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, and `MISCONCEPTION` rows were predicted as `MISSING_KEY_CONCEPT`. This means the first concept coverage pass is too strict for broad classification, even though it is useful for finding missing concepts.

`MISCONCEPTION` precision was high at `1.000`, but recall was low at `0.125`. This means the current misconception rules are conservative: when they fire, they are reliable, but they miss many misconception examples.

`OFF_TOPIC` remained reasonably precise at `0.846`, but recall dropped to `0.275`. The hybrid evaluator often labeled off-topic answers as `INCORRECT`, which means off-topic handling needs stronger separation before concept checks.

`CORRECT` precision stayed high at `1.000`, but recall was only `0.050`. Correct paraphrases are often marked as missing concepts because keyword and phrase matching do not recognize enough paraphrases.

## Risks And Limitations

- Concept coverage is too strict for paraphrased correct answers.
- Missing-concept detection overfires when concept aliases are incomplete.
- Misconception patterns are high precision but low recall.
- Hybrid accuracy is currently lower than both lexical and semantic baselines.
- OFF_TOPIC recall is weaker than semantic similarity.
- The evaluator should not be integrated into the UI in this state.
- Threshold tuning alone is unlikely to solve the concept alias and pattern coverage limits.

## Recommendation For Next Step

Keep the hybrid evaluator as a diagnostic-rule baseline, not as a replacement for semantic similarity.

The next step should be to improve hybrid design safely by:

1. Expanding concept aliases for common CS paraphrases.
2. Adding more misconception patterns from the reviewed dataset.
3. Combining semantic similarity and concept coverage more carefully so correct paraphrases are not over-labeled as missing concepts.
4. Strengthening off-topic detection before applying concept coverage.
5. Re-evaluating hybrid after each small improvement.

Do not integrate the hybrid evaluator into the UI yet. Do not train or fine-tune yet. The current result is useful because it proves that concept and misconception signals can recover labels that similarity misses, but it also shows the first implementation needs refinement before user-facing use.
