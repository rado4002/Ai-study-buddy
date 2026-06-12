# Answer Evaluation Baseline Analysis

## Purpose

This baseline exists to measure the simplest possible answer evaluator before improving it. The goal is not to prove that lexical similarity is good enough. The goal is to establish a clear reference point for the Student Answer Evaluation subsystem so later semantic or classifier-based approaches can be compared against it.

## Dataset Summary

The evaluation uses `training/answer_evaluation/datasets/prototype_cs_short_answer_dataset.csv`.

- Total examples: 48
- Topics: 8 Computer Science topics
- Topics covered: Stack, Queue, Recursion, Function, Loop, Class/Object, Binary Search, Primary Key
- Labels: 6
- Label distribution: balanced, with 8 examples per label

Labels:

- `CORRECT`
- `PARTIALLY_CORRECT`
- `MISSING_KEY_CONCEPT`
- `MISCONCEPTION`
- `INCORRECT`
- `OFF_TOPIC`

## Baseline Method

The baseline uses `SimilarityAnswerEvaluator` with default settings.

The default evaluator uses the lexical fallback path:

- `SequenceMatcher` string similarity
- token overlap
- no semantic model is forced
- no model training is used
- no dataset-specific threshold tuning is applied

This means the evaluator judges student answers by surface text similarity against the reference answer. It does not reason about concepts, misconceptions, missing prerequisites, or whether a student answer is educationally useful.

## Results Summary

Baseline accuracy:

```text
0.271
```

Per-label F1:

```text
CORRECT: 0.000
PARTIALLY_CORRECT: 0.000
MISSING_KEY_CONCEPT: 0.000
MISCONCEPTION: 0.000
INCORRECT: 0.294
OFF_TOPIC: 0.696
```

Confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,0,7,0,0,1,0
PARTIALLY_CORRECT,0,0,0,0,7,1
MISSING_KEY_CONCEPT,0,0,0,0,6,2
MISCONCEPTION,0,0,0,0,7,1
INCORRECT,0,0,0,0,5,3
OFF_TOPIC,0,0,0,0,0,8
```

Best-performing label:

- `OFF_TOPIC`, with F1 `0.696`

Weakest labels:

- `CORRECT`, `PARTIALLY_CORRECT`, `MISSING_KEY_CONCEPT`, and `MISCONCEPTION`, all with F1 `0.000`

## Interpretation

The baseline performs best on `OFF_TOPIC` answers because unrelated answers usually share very few words with the reference answer. Lexical similarity is reasonably good at detecting answers that are clearly about a different subject.

The baseline performs poorly on real learning-diagnosis labels. It never predicts `MISSING_KEY_CONCEPT` or `MISCONCEPTION`, because the current threshold system only maps similarity into `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, or `OFF_TOPIC`. Even when a student answer is meaningfully related, the lexical score usually pushes it into `INCORRECT`.

The `CORRECT` F1 is also `0.000`. This is important: correct student answers often paraphrase the reference answer instead of repeating it exactly. A lexical baseline can under-score good paraphrases when they use different words.

## Failure Pattern Analysis

Several failure patterns are visible from the confusion matrix.

Correct paraphrases may be marked too low:

- Seven `CORRECT` examples were predicted as `PARTIALLY_CORRECT`.
- One `CORRECT` example was predicted as `INCORRECT`.
- This shows that surface similarity is too brittle for valid alternative wording.

Partial answers may look similar but still miss concepts:

- Most `PARTIALLY_CORRECT` examples were predicted as `INCORRECT`.
- A partial answer can contain related words while still missing the reason, condition, or mechanism that matters.

Missing key concepts require concept-level reasoning:

- Six `MISSING_KEY_CONCEPT` examples were predicted as `INCORRECT`.
- Two were predicted as `OFF_TOPIC`.
- The evaluator cannot tell the difference between a related answer missing a core idea and a generally weak answer.

Misconceptions may share vocabulary with correct answers:

- Seven `MISCONCEPTION` examples were predicted as `INCORRECT`.
- A misconception often uses the right topic words but applies them incorrectly, such as confusing stack order with queue order.
- Word matching alone cannot detect that the student has the wrong mental model.

Off-topic answers are easier:

- All `OFF_TOPIC` examples were predicted correctly.
- This is the strongest signal the lexical baseline can detect because unrelated answers have low word overlap.

## Educational Meaning

Similarity alone is insufficient for diagnosis-quality feedback.

AI Study Buddy needs to identify whether a student:

- understands the main idea
- partially understands the idea
- missed a key concept
- holds a misconception
- gave an unrelated answer

Those distinctions require concept-level analysis. Lexical overlap is not enough because it measures text resemblance, not student understanding.

For learning support, a low similarity score should not automatically mean the student is wrong. A student may express the right idea in different words. A high similarity score also should not automatically mean the student understands the concept, because a misconception can reuse the same vocabulary.

## Next Recommended Step

The next recommended step is semantic baseline comparison.

Specifically:

1. Run a `SentenceTransformer` semantic baseline if the local dependency and model are available.
2. Compare lexical baseline metrics against semantic similarity metrics on the same prototype dataset.
3. Inspect whether semantic similarity improves correct paraphrases and partial-answer recognition.
4. After more reviewed data exists, consider an embedding-based classifier.

Do not move to UI integration yet. Do not fine-tune a model yet. The next useful work is still evaluation-focused.

## Final Conclusion

The low baseline score is useful evidence, not a failure.

It shows that the current lexical similarity baseline can detect clearly off-topic answers, but it cannot provide reliable diagnosis for student understanding. This justifies moving beyond lexical similarity toward semantic comparison and eventually classifier-based evaluation after more labeled data is available.

