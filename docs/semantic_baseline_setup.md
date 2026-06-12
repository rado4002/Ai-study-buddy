# Semantic Baseline Setup

The semantic baseline uses `SimilarityAnswerEvaluator(use_semantic_model=True)`, which lazily loads a local `SentenceTransformer` model only when semantic evaluation runs.

## Diagnostic Command

Run:

```bash
python training/answer_evaluation/check_semantic_baseline.py
```

The diagnostic reports:

- active Python executable
- whether `sentence_transformers` imports
- package version when available
- configured model name
- whether `SentenceTransformer(model_name)` loads
- whether two test sentences can be encoded
- cosine similarity for the test pair

## Expected Model

The current default semantic model is:

```text
all-MiniLM-L6-v2
```

## Common Fixes

If the diagnostic fails:

- Install project requirements in the active environment.
- Verify the correct virtual environment is active.
- Ensure internet access or a local model cache is available.
- Pre-download the SentenceTransformer model before running the comparison.

Do not change answer-evaluation thresholds or UI behavior just to make the semantic baseline run. This step is evaluation-only.

## Local Repair Record

Active Python used for the semantic baseline:

```text
C:\Users\LEGION\miniconda31\python.exe
```

Dependency issue found:

```text
sentence-transformers was installed, but import failed because httpx was missing from the active environment.
```

Repair command used:

```bash
python -m pip install --upgrade --force-reinstall httpx --target C:\Users\LEGION\miniconda31\Lib\site-packages
```

Final diagnostic status:

```text
sentence-transformers import: ok
sentence-transformers version: 5.5.1
Model name: all-MiniLM-L6-v2
Model load: ok
Encoding test: ok
Cosine similarity: available
```

Semantic comparison status after repair:

```text
Lexical accuracy: 0.271
Semantic accuracy: 0.500
```

Next command to rerun comparison:

```bash
python training/answer_evaluation/compare_baselines.py
```
