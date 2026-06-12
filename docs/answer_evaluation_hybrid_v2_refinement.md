# Hybrid V2 Refinement Notes

## Purpose

Step 18A refined `HybridAnswerEvaluator` using the Step 17 audit evidence. The goal was to reduce rule drift, improve concept and misconception diagnosis, and avoid random threshold tuning.

No UI, RAG, LLM, quiz, correction, database, dataset, training, fine-tuning, lexical baseline, or semantic baseline behavior was changed.

## Audit Evidence Used

Before refinement, the Step 17 audit showed:

```text
accuracy: 0.300
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.105
MISCONCEPTION F1: 0.222
INCORRECT F1: 0.354
OFF_TOPIC F1: 0.597
```

Key error counts:

```text
false MISSING_KEY_CONCEPT predictions: 50
missed MISSING_KEY_CONCEPT rows: 35
false MISCONCEPTION predictions: 0
missed MISCONCEPTION rows: 35
correct answers downgraded: 35
off-topic answers not detected: 17
```

## Failure Hypotheses

The audit supported these hypotheses:

- `MISSING_KEY_CONCEPT` was over-predicted because concept coverage was too literal.
- Correct paraphrases were downgraded when they used valid wording not covered by concept aliases.
- `MISCONCEPTION` was high precision but low recall because the pattern library was too small.
- Some off-topic answers were still treated as related because the off-topic threshold was too permissive.
- The audit duplicated hybrid decision logic, creating drift risk after future evaluator changes.

## Trace And Audit Alignment

`HybridAnswerEvaluator` now exposes a trace method:

```text
evaluate_with_trace(input_data)
```

Normal `evaluate(...)` still returns `EvaluationResult`.

The trace includes:

- final `EvaluationResult`
- similarity score
- concept coverage ratio
- present concepts
- missing concepts
- misconception detection result
- misconception name, reason, and matched pattern
- final decision rule fired
- short decision explanation

`training/answer_evaluation/audit_hybrid_decisions.py` now uses this evaluator trace instead of reproducing decision logic. This prevents evaluator and audit behavior from drifting.

## Alias Improvements

Reusable CS concept aliases were added for:

- LIFO: last in first out, last inserted first removed, most recent item removed first
- FIFO: first in first out, first inserted first removed, earliest item removed first
- sorted input: sorted list, ordered list, sorted array, ordered array
- recursion: function calls itself, self-calling function, stopping condition, smaller problem
- loop: repeated execution, repeats instructions, prevent infinite loop
- class and object: blueprint, template for objects, instance of a class
- database keys: unique identifier, references another table, links tables
- linked lists: next pointer, change links, no shifting
- inheritance: parent class, child class, reuse behavior, extend behavior
- supervised learning: labeled examples, target output

Aliases were kept specific to reusable CS expressions. Broad terms such as "thing", "data", "process", and "value" were not added.

## Misconception Pattern Improvements

High-confidence patterns were added for:

- stack confused with FIFO
- stack push confused with pop
- queue confused with LIFO
- dequeue confused with enqueue
- binary search on unsorted input
- binary search starting from the first element
- primary key not unique
- recursion stopping only by memory exhaustion
- function confused with variable
- function parameter confused with output
- loop runs once
- stopping condition causes repeated execution forever
- array stores only one value
- array index confused with stored value
- linked list confused with array indexing
- inheritance described as object creation rather than receiving parent behavior
- supervised learning without labels

The detector remains conservative: after refinement there were still zero false `MISCONCEPTION` predictions.

## Decision Logic Change

The evaluator now centralizes the final decision and trace in one path. The decision order is:

1. `OFF_TOPIC`
2. strong `CORRECT`
3. strong `MISCONCEPTION`
4. `MISSING_KEY_CONCEPT`
5. `PARTIALLY_CORRECT`
6. `INCORRECT`

The off-topic threshold was tightened slightly to protect against unrelated answers reaching concept checks. Concept aliases are applied before missing concept decisions.

## Before And After Metrics

Expanded dataset:

```text
training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
total rows: 240
```

Before Step 18A:

```text
accuracy: 0.300
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.105
MISCONCEPTION F1: 0.222
INCORRECT F1: 0.354
OFF_TOPIC F1: 0.597
```

After Step 18A:

```text
accuracy: 0.383
CORRECT F1: 0.222
PARTIALLY_CORRECT F1: 0.200
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.596
INCORRECT F1: 0.415
OFF_TOPIC F1: 0.607
```

Comparison with baselines after refinement:

```text
Lexical accuracy: 0.308
Semantic accuracy: 0.408
Hybrid accuracy: 0.383
```

The hybrid remains below semantic overall, but it is now much stronger on `MISCONCEPTION` and still detects `MISSING_KEY_CONCEPT` above zero.

## Error Count Changes

```text
false MISSING_KEY_CONCEPT predictions: 50 -> 45
correct answers downgraded: 35 -> 35
missed MISCONCEPTION rows: 35 -> 23
off-topic answers not detected: 17 -> 3
```

`MISSING_KEY_CONCEPT` over-prediction improved but remains a major issue. Correct answer downgrades did not improve, which means paraphrase-safe concept coverage still needs work.

## Tradeoffs

Benefits:

- Hybrid accuracy improved from 0.300 to 0.383.
- `MISCONCEPTION` F1 improved from 0.222 to 0.596.
- `MISSING_KEY_CONCEPT` F1 stayed above zero and improved slightly.
- `INCORRECT` and `OFF_TOPIC` F1 both improved.
- Audit and evaluator decision logic are now aligned through a shared trace method.

Costs:

- `CORRECT` F1 did not recover.
- `PARTIALLY_CORRECT` F1 did not improve.
- False `MISSING_KEY_CONCEPT` predictions remain high.
- Tighter off-topic protection reduced missed off-topic rows, but some related incomplete answers now fall to `OFF_TOPIC`.
- Semantic baseline is still stronger overall.

## Remaining Limitations

- Phrase aliases are still not enough for robust paraphrase understanding.
- Concept coverage remains brittle when key concepts are abstract or expressed indirectly.
- Missing key concept detection still depends on dataset-provided concept wording.
- Misconception recall improved, but rule coverage is still incomplete.
- The hybrid is explainable, but not yet stable enough for UI integration.

## Recommendation For Step 19

Step 19 should evaluate a semantic-assisted hybrid path before classifier training or UI integration.

Recommended direction:

- keep the current hybrid as the explainable diagnostic baseline
- use semantic similarity as a stronger signal for correct-answer protection and relatedness
- keep expanding concept aliases only when reusable and audit-supported
- compare semantic baseline, hybrid v2, and semantic-assisted hybrid on `cs_short_answer_dataset_v2.csv`

Classifier work should wait until after this comparison. The current evidence shows rule improvements are still useful, but concept completeness and paraphrase handling likely need semantic support.
