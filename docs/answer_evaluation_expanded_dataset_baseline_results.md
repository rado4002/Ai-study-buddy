# Expanded Dataset Baseline Results

## Purpose

This document records Step 12 of the Student Answer Evaluation work: re-evaluating the lexical and semantic baselines on the expanded reviewed dataset.

The goal is to check whether the stronger semantic baseline remains useful when tested against a larger and more varied dataset. This is evaluation-only. It does not change the Streamlit UI, quiz generation, correction behavior, prompts, LLM, RAG, database, evaluator thresholds, or dataset labels.

## Expanded Dataset Summary

Dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

The dataset contains:

- 240 reviewed Computer Science short-answer rows
- 21 topics
- 6 balanced labels
- 40 examples per label

Label distribution:

```text
CORRECT: 40
PARTIALLY_CORRECT: 40
MISSING_KEY_CONCEPT: 40
MISCONCEPTION: 40
INCORRECT: 40
OFF_TOPIC: 40
```

The expanded dataset preserves the earlier reviewed examples and adds targeted examples for underrepresented topics, missing key concepts, misconceptions, and partial understanding.

## Lexical Results On V2

Lexical evaluator:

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

Confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,1,14,0,0,23,2
PARTIALLY_CORRECT,0,3,0,0,24,13
MISSING_KEY_CONCEPT,0,0,0,0,19,21
MISCONCEPTION,0,2,0,0,31,7
INCORRECT,0,0,0,0,33,7
OFF_TOPIC,0,0,0,0,3,37
```

## Semantic Results On V2

Semantic evaluator:

```text
SimilarityAnswerEvaluator(use_semantic_model=True)
```

Model:

```text
all-MiniLM-L6-v2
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

Confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,14,22,0,0,4,0
PARTIALLY_CORRECT,3,16,0,0,12,9
MISSING_KEY_CONCEPT,1,11,0,0,20,8
MISCONCEPTION,3,17,0,0,19,1
INCORRECT,0,3,0,0,28,9
OFF_TOPIC,0,0,0,0,0,40
```

## Comparison With 48-Row Prototype Results

Earlier prototype dataset:

```text
training/answer_evaluation/datasets/prototype_cs_short_answer_dataset.csv
```

Prototype accuracy:

```text
Lexical accuracy: 0.271
Semantic accuracy: 0.500
```

Expanded v2 accuracy:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
```

Per-label F1 comparison:

```text
label,prototype_lexical_f1,prototype_semantic_f1,v2_lexical_f1,v2_semantic_f1
CORRECT,0.000,0.857,0.049,0.459
PARTIALLY_CORRECT,0.000,0.333,0.102,0.294
MISSING_KEY_CONCEPT,0.000,0.000,0.000,0.000
MISCONCEPTION,0.000,0.000,0.000,0.000
INCORRECT,0.294,0.500,0.382,0.455
OFF_TOPIC,0.696,0.889,0.583,0.748
```

## Interpretation

Semantic similarity remains the stronger non-trained baseline.

On the expanded dataset, semantic accuracy is `0.408`, compared with lexical accuracy of `0.308`. Semantic similarity also improves F1 for `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, and `OFF_TOPIC`.

The semantic result dropped from `0.500` on the 48-row prototype to `0.408` on the 240-row dataset. This is expected because the expanded dataset includes more varied paraphrases, more incomplete answers, and more targeted misconception cases. The larger dataset is a better stress test for diagnosis quality.

`CORRECT` remains substantially stronger under semantic similarity than lexical similarity. However, semantic recall for `CORRECT` is only `0.350`, and many correct answers are still predicted as `PARTIALLY_CORRECT`.

`OFF_TOPIC` remains the strongest label. Semantic similarity correctly identifies all 40 off-topic answers in this run, with recall `1.000` and F1 `0.748`.

`PARTIALLY_CORRECT` improved under semantic similarity, but it is still weak. Many partial answers are predicted as `INCORRECT` or `OFF_TOPIC`, showing that similarity score thresholds do not reliably represent partial understanding.

`MISSING_KEY_CONCEPT` and `MISCONCEPTION` remain at F1 `0.000`. This is the most important result. The evaluator does not predict these labels because its threshold rules only map similarity to `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, or `OFF_TOPIC`. More importantly, semantic similarity by itself does not check required concept coverage or identify wrong mental models.

## Educational Meaning

Semantic similarity is useful for broad answer closeness, but it is not enough for learning diagnosis.

AI Study Buddy needs to identify whether a student:

- expressed the expected idea in different words
- understood only part of the idea
- omitted a required concept
- used a wrong mental model
- gave a wrong answer
- answered something unrelated

The v2 results show that similarity helps with paraphrases and unrelated answers, but it does not solve concept completeness or misconception detection.

## Next Recommendation

Keep the semantic baseline as the stronger non-trained baseline.

Do not integrate this evaluator into the UI yet if diagnosis labels are expected. The current semantic baseline still cannot detect `MISSING_KEY_CONCEPT` or `MISCONCEPTION`.

Do not fine-tune yet unless the dataset is expanded further and reviewed carefully. The v2 dataset is a useful evaluation set, but classifier training should be planned deliberately.

The next engineering step should be one of:

1. Design an embedding-based classifier plan using the reviewed dataset.
2. Design a hybrid evaluator plan that combines semantic similarity with concept coverage checks and misconception signals.
3. Re-run baseline experiments with the v2 dataset as a fixed benchmark before implementing a new evaluator.

The likely next direction is a hybrid evaluator or embedding-based classifier, not threshold tuning alone.

## Final Conclusion

Step 12 confirms the earlier finding on a larger dataset.

Semantic similarity is better than lexical similarity, but it is still not diagnosis-complete. It improves correct paraphrase recognition and off-topic detection, but it still fails missing-key-concept and misconception diagnosis. The expanded dataset makes this weakness clearer and provides a stronger benchmark for the next evaluator design.
