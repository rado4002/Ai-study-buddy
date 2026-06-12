# Hybrid Answer Evaluator Design

## Purpose

The Hybrid Answer Evaluator is needed because similarity alone is not enough for learning diagnosis.

The lexical baseline and semantic baseline both compare the student answer to the reference answer. Semantic similarity is stronger because it recognizes paraphrases better than lexical matching. However, the expanded dataset results show that semantic similarity still fails the two labels that matter most for diagnosis-quality feedback: missing key concepts and misconceptions.

The hybrid evaluator should keep semantic similarity as a useful signal, but combine it with concept coverage and misconception pattern checks. The goal is to produce an `EvaluationResult` that explains student understanding more directly than a similarity score can.

## Evidence

Expanded dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

Baseline results on 240 reviewed CS short-answer rows:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
MISSING_KEY_CONCEPT F1: 0.000
MISCONCEPTION F1: 0.000
```

Semantic similarity improved broad answer matching, especially `CORRECT`, `INCORRECT`, and `OFF_TOPIC`, but it did not solve concept completeness or wrong mental model detection.

## Proposed Pipeline

```text
Question + Reference Answer + Student Answer + Key Concepts + Misconception Patterns
↓
Semantic Similarity
↓
Concept Coverage Check
↓
Misconception Pattern Check
↓
Decision Logic
↓
EvaluationResult
↓
FeedbackGenerator
```

The evaluator should remain local-first and deterministic by default. It should not call the LLM, modify quiz correction, write to the database, or depend on UI state.

## Components

### Semantic Similarity Component

This component compares `reference_answer` and `student_answer`.

Responsibilities:

- Reuse the existing semantic similarity behavior from `SimilarityAnswerEvaluator`.
- Keep model loading lazy.
- Fall back safely if the semantic model is unavailable.
- Produce a normalized similarity score from `0.0` to `1.0`.

Purpose:

- Detect correct paraphrases.
- Separate related answers from clearly unrelated answers.
- Preserve the stronger non-trained baseline signal.

### Concept Coverage Component

This component checks whether the student answer contains the expected key concepts.

Inputs:

- `student_answer`
- `key_concepts`
- optional `topic`

Responsibilities:

- Normalize student text and concept text.
- Check exact or lightweight phrase matches first.
- Support simple aliases later, such as `last in first out` for `LIFO`.
- Return present concepts, missing concepts, and a coverage score.

Purpose:

- Detect answers that are related but incomplete.
- Support `MISSING_KEY_CONCEPT`.
- Help distinguish `CORRECT` from `PARTIALLY_CORRECT`.

### Misconception Detection Component

This component checks whether the student answer matches known wrong patterns.

Inputs:

- `student_answer`
- optional `topic`
- misconception pattern list

Responsibilities:

- Match topic-specific wrong ideas.
- Return whether a misconception was detected.
- Return a short misconception reason when possible.

Example patterns:

- Stack: answer says the oldest item is removed first.
- Queue: answer says the newest item is removed first.
- Binary Search: answer says binary search sorts the list first.
- Primary Key: answer says duplicate primary keys are allowed.
- Supervised Learning: answer says it uses no labels.

Purpose:

- Detect wrong mental models that may still use related vocabulary.
- Support `MISCONCEPTION`.
- Improve feedback beyond generic incorrectness.

### Decision Logic Component

This component combines similarity, concept coverage, and misconception signals into one label.

Responsibilities:

- Apply label priority.
- Produce `EvaluationResult`.
- Set `score`, `confidence`, `similarity`, `missing_concepts`, and `misconception_detected`.
- Use `EvaluatorType.HYBRID`.

The score should remain interpretable. A first version can combine:

- semantic similarity
- concept coverage
- misconception penalty

The exact scoring formula should be tested against the v2 dataset and documented before implementation.

### Feedback Generation Connection

The hybrid evaluator should not duplicate feedback wording.

It should return:

- label
- score
- diagnosis
- missing concepts
- misconception flag
- evaluator type

Then `AnswerEvaluationService` can continue using `FeedbackGenerator` to produce student-facing feedback. This preserves the existing service design and centralizes feedback logic.

## Label Priority

Use this priority order:

1. `OFF_TOPIC` if similarity is very low.
2. `MISCONCEPTION` if a known wrong pattern is detected.
3. `MISSING_KEY_CONCEPT` if the answer is related but required concepts are missing.
4. `CORRECT` if similarity and concept coverage are high.
5. `PARTIALLY_CORRECT` if some concepts are present.
6. `INCORRECT` otherwise.

`MISCONCEPTION` should be checked before `MISSING_KEY_CONCEPT` because a misconception often also omits the correct concept. For example, if a student says a stack removes the first item added, the answer is missing `LIFO`, but the more important diagnosis is that the student is confusing stack behavior with queue behavior. Marking it only as missing a key concept would hide the wrong mental model.

## Required Inputs

The hybrid evaluator needs:

- `question`
- `reference_answer`
- `student_answer`
- `key_concepts`
- misconception patterns
- optional `topic`

The current `AnswerEvaluationInput` already provides:

- `question`
- `reference_answer`
- `student_answer`
- optional `subject`
- optional `topic`
- optional `difficulty`
- optional `learning_level`

The reviewed dataset already includes useful training and evaluation fields:

- `key_concepts`
- `missing_concepts`
- `misconception_detected`
- `feedback_hint`

The implementation step must decide how to pass `key_concepts` and misconception patterns into the evaluator without breaking the existing contract. A safe first approach is to configure the hybrid evaluator with topic-level concept and misconception data rather than changing `AnswerEvaluationInput`.

## Future File Plan

Proposed files for a later implementation step:

- `services/answer_evaluation/hybrid_evaluator.py`
- `services/answer_evaluation/concept_coverage.py`
- `services/answer_evaluation/misconception_detector.py`
- `services/answer_evaluation/misconception_patterns.py`
- `tests/test_hybrid_evaluator.py`

Do not create these files until the implementation step.

## Examples

### CORRECT

Question:

```text
What order does a stack use?
```

Reference answer:

```text
A stack uses last-in first-out order where the newest item is removed first.
```

Student answer:

```text
The most recently added item is the first one removed.
```

Expected label:

```text
CORRECT
```

Reason:

The answer is a paraphrase of LIFO and covers the central stack ordering concept.

### PARTIALLY_CORRECT

Question:

```text
What does dequeue remove?
```

Reference answer:

```text
Dequeue removes the front item from a queue.
```

Student answer:

```text
It removes an item from the queue.
```

Expected label:

```text
PARTIALLY_CORRECT
```

Reason:

The student knows dequeue removes an item, but does not mention the front of the queue.

### MISSING_KEY_CONCEPT

Question:

```text
Why does binary search need sorted input?
```

Reference answer:

```text
Binary search needs sorted input because it discards half the search space based on order.
```

Student answer:

```text
It checks the middle item.
```

Expected label:

```text
MISSING_KEY_CONCEPT
```

Reason:

The answer is related to binary search, but it omits the sorted-input requirement and the reason half the search space can be discarded.

### MISCONCEPTION

Question:

```text
What order does a stack use?
```

Reference answer:

```text
A stack uses last-in first-out order where the newest item is removed first.
```

Student answer:

```text
A stack removes the oldest item first.
```

Expected label:

```text
MISCONCEPTION
```

Reason:

The student is not merely incomplete. The answer shows the specific wrong mental model that a stack behaves like a FIFO queue.

### INCORRECT

Question:

```text
What is a primary key?
```

Reference answer:

```text
A primary key uniquely identifies each row in a database table.
```

Student answer:

```text
A primary key encrypts the database.
```

Expected label:

```text
INCORRECT
```

Reason:

The answer is about databases but gives the wrong purpose and does not match a known misconception pattern.

### OFF_TOPIC

Question:

```text
What is supervised learning?
```

Reference answer:

```text
Supervised learning trains a model using labeled examples with known target outputs.
```

Student answer:

```text
Rainbows appear when light bends through water drops.
```

Expected label:

```text
OFF_TOPIC
```

Reason:

The answer is unrelated to the question and reference answer.

## Evaluation Plan

After implementation, compare:

- lexical baseline
- semantic baseline
- hybrid evaluator

Use the same metrics already implemented for baseline evaluation:

- accuracy
- precision
- recall
- F1
- confusion matrix

Primary success criteria:

- improve `MISSING_KEY_CONCEPT` F1 above `0.000`
- improve `MISCONCEPTION` F1 above `0.000`
- keep `OFF_TOPIC` strong
- avoid hurting `CORRECT` too much

The expanded v2 dataset should be used as the first benchmark:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
```

The evaluator should be considered useful only if it improves diagnosis labels without reducing the system to brittle keyword matching.

## Risks

- Keyword matching may be too strict.
- Concept coverage may fail valid paraphrases.
- Misconception rules may be incomplete.
- Rules may overfit the reviewed dataset.
- Topic-specific patterns may not generalize to new uploaded material.
- A low-quality concept list can cause false missing-concept labels.
- A known misconception rule may fire on a student answer that is actually negating the misconception.

These risks should be handled with small implementation steps, focused tests, and careful evaluation on the expanded dataset.

## Final Recommendation

Implement the hybrid evaluator before classifier training.

This approach is explainable, local-first, and directly targets the two labels that similarity failed to detect: `MISSING_KEY_CONCEPT` and `MISCONCEPTION`. It also creates a stronger baseline for any future trained model. A classifier can be considered later, after the hybrid evaluator establishes which concept and misconception signals are most useful.
