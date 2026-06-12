# Answer Evaluation Semantic Baseline Comparison

## Purpose

This comparison checks whether a semantic `SentenceTransformer` baseline improves on the lexical baseline for Student Answer Evaluation. The goal is to compare two non-trained approaches before considering any classifier or training work.

This is still evaluation-only work. It does not change the app, quiz correction flow, RAG, prompts, database, or Streamlit UI.

## Dataset Summary

The comparison uses:

`training/answer_evaluation/datasets/prototype_cs_short_answer_dataset.csv`

Dataset properties:

- 48 examples
- 8 Computer Science topics
- 6 labels
- Balanced distribution with 8 examples per label

Labels:

- `CORRECT`
- `PARTIALLY_CORRECT`
- `MISSING_KEY_CONCEPT`
- `MISCONCEPTION`
- `INCORRECT`
- `OFF_TOPIC`

## Lexical Baseline

The lexical baseline uses:

`SimilarityAnswerEvaluator(use_semantic_model=False)`

This uses:

- `SequenceMatcher`
- token overlap
- existing thresholds
- no semantic model
- no training
- no threshold tuning

Lexical result:

```text
Accuracy: 0.271

CORRECT F1: 0.000
PARTIALLY_CORRECT F1: 0.000
MISSING_KEY_CONCEPT F1: 0.000
MISCONCEPTION F1: 0.000
INCORRECT F1: 0.294
OFF_TOPIC F1: 0.696
```

Lexical confusion matrix:

```text
expected\predicted,CORRECT,PARTIALLY_CORRECT,MISSING_KEY_CONCEPT,MISCONCEPTION,INCORRECT,OFF_TOPIC
CORRECT,0,7,0,0,1,0
PARTIALLY_CORRECT,0,0,0,0,7,1
MISSING_KEY_CONCEPT,0,0,0,0,6,2
MISCONCEPTION,0,0,0,0,7,1
INCORRECT,0,0,0,0,5,3
OFF_TOPIC,0,0,0,0,0,8
```

## Semantic Baseline

The semantic baseline attempts to use:

`SimilarityAnswerEvaluator(use_semantic_model=True)`

The model is loaded lazily only when the semantic comparison is run. In this environment, the semantic model could not load or generate embeddings locally, so semantic metrics are unavailable for this run.

Observed semantic result:

```text
Semantic accuracy: unavailable
Reason: Semantic model could not load or generate embeddings locally.
```

No semantic confusion matrix is available from this run.

## Side-by-Side Comparison

```text
label,lexical_f1,semantic_f1
CORRECT,0.000,unavailable
PARTIALLY_CORRECT,0.000,unavailable
MISSING_KEY_CONCEPT,0.000,unavailable
MISCONCEPTION,0.000,unavailable
INCORRECT,0.294,unavailable
OFF_TOPIC,0.696,unavailable
```

Because the semantic model was unavailable, this run cannot answer whether semantic similarity improves correct paraphrases or partial-answer recognition.

## Interpretation

The lexical baseline result remains the only measured result for this environment.

The existing lexical result shows:

- `OFF_TOPIC` performs best because unrelated answers have low word overlap.
- `CORRECT` paraphrases are not recognized reliably.
- `PARTIALLY_CORRECT` answers are mostly collapsed into `INCORRECT`.
- `MISSING_KEY_CONCEPT` and `MISCONCEPTION` are not predicted by the current threshold mapping.

If semantic similarity becomes available, it should be tested against the same dataset without changing thresholds first. The key questions are:

- Does semantic similarity improve correct paraphrases?
- Does it improve partial answers?
- Does it still struggle with missing key concepts and misconceptions?

Even if semantic similarity improves `CORRECT` and `PARTIALLY_CORRECT`, it may still be insufficient for diagnosis labels. Missing key concepts and misconceptions usually require concept-level classification, not just closeness between two embeddings.

## Next Recommendation

Next recommended step:

1. Make the local `SentenceTransformer` model available.
2. Rerun `python training/answer_evaluation/compare_baselines.py`.
3. Compare lexical and semantic metrics on the same 48-row dataset.
4. If diagnosis labels remain weak, plan an embedding/classifier approach after adding more reviewed data.

Do not move to UI integration yet.

Do not fine-tune with only 48 rows.

## Conclusion

Step 9 establishes the comparison path and confirms that the semantic baseline is not currently available in this environment. The project can still proceed safely: the lexical baseline is documented, the semantic comparison script is ready, and the next work should focus on making semantic evaluation reproducible before considering classifiers.

