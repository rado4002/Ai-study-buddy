# Answer Evaluation Integration Plan

## Purpose Of Step 36

Step 36 designs how the frozen Answer Evaluation subsystem should connect to the AI Study Buddy MVP.

This is planning only. It does not modify `app.py`, UI code, RAG code, LLM code, quiz generation, correction logic, database code, evaluator logic, datasets, aliases, or thresholds.

## Current AI Study Buddy MVP Flow

The current local-first workflow is:

1. The learner selects a profile and subject.
2. The learner uploads a PDF, DOCX, or TXT document.
3. The app extracts text, chunks it, stores document metadata in SQLite, embeds chunks locally, and stores vectors in ChromaDB.
4. Ask, Explanation, Lesson Map, Quiz, and Review modes unlock after retrieval is ready.
5. Quiz Mode retrieves document-scoped chunks and calls `services.quiz.generate_grounded_quiz`.
6. The learner writes an answer for each generated question.
7. The current correction path calls `services.quiz.correct_answer`, which builds an LLM prompt from the question, expected answer, learner answer, source context, and profile.
8. `app.py` renders the correction result, persists a `QuizResult`, and updates weak-topic tracking.

## Current Answer Evaluation Subsystem Flow

The Answer Evaluation subsystem currently provides:

- `AnswerEvaluationInput`: question, reference answer, student answer, optional subject/topic/difficulty/learning level.
- `AnswerEvaluationService`: service boundary that accepts `AnswerEvaluationInput` and returns `EvaluationResult`.
- `HybridAnswerEvaluator`: current best evaluator behavior.
- `EvaluationResult`: label, score, confidence, diagnosis, feedback, evaluator type, similarity, missing concepts, and misconception signal.
- Frozen reviewed benchmark: `cs_short_answer_dataset_v3_reviewed_benchmark`.

Frozen benchmark:

```text
dataset: training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv
rollback: training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv
row count: 240
freeze decision: freeze_v3_now_with_documented_limitations
```

Known benchmark limitation:

```text
v3 is reviewed but imbalanced: MISSING_KEY_CONCEPT = 31, INCORRECT = 49
```

## Proposed Integrated Workflow

Recommended Step 37 workflow:

1. Quiz Mode generates a grounded quiz exactly as it does now.
2. The learner submits an answer for a generated quiz question.
3. A service-layer integration function builds `AnswerEvaluationInput` from the quiz question and learner answer.
4. The Answer Evaluation service evaluates the answer locally.
5. The existing LLM correction path remains available as a fallback or explanatory supplement.
6. The app maps the evaluation result to the existing correction display shape.
7. The app persists the result through the existing `QuizResult` path.
8. Weak-topic tracking continues to use persisted score/topic data.

This keeps integration local-first and avoids pushing evaluator calls directly into unrelated app layers.

## Integration Boundary

Recommended boundary:

```text
services.quiz or a small service adapter calls services.answer_evaluation.AnswerEvaluationService.
```

The UI should not instantiate `HybridAnswerEvaluator` directly. `app.py` should call a quiz/correction service function and receive a correction-shaped dictionary, as it does today.

This boundary keeps:

- Streamlit rendering in `app.py`
- answer-evaluation logic in `services/answer_evaluation/`
- quiz/correction orchestration in `services/quiz.py` or a small adapter
- persistence in repositories

## Data Contract

Input to Answer Evaluation:

```text
question: generated quiz question text
reference_answer: generated expected answer / answer guide
student_answer: learner answer from text area
subject: optional subject name
topic: question topic, skill_tested, or quiz topic
difficulty: generated quiz difficulty
learning_level: selected profile name
```

Output from Answer Evaluation:

```text
label: CORRECT | PARTIALLY_CORRECT | MISSING_KEY_CONCEPT | MISCONCEPTION | INCORRECT | OFF_TOPIC
score: 0.0 to 1.0
confidence: LOW | MEDIUM | HIGH
diagnosis: short diagnostic explanation
feedback: learner-facing feedback
evaluator_type: HYBRID or other configured evaluator type
similarity: optional similarity score
missing_concepts: list of missing concepts
misconception_detected: boolean
```

Correction-shaped adapter output for the existing app:

```text
status: correct | partial | incorrect
what_went_well: short text
what_is_missing_or_confused: short text
expected_answer: generated expected answer
explanation: evaluator diagnosis or feedback
recommended_next_step: focused practice suggestion
diagnostic_notes: evaluator type, confidence, label, missing concepts
topic: quiz topic or skill
raw_evaluation: structured evaluation payload for debugging/persistence
```

Recommended label-to-status mapping:

```text
CORRECT -> correct
PARTIALLY_CORRECT -> partial
MISSING_KEY_CONCEPT -> partial
MISCONCEPTION -> incorrect
INCORRECT -> incorrect
OFF_TOPIC -> incorrect
```

## Connection To Quiz Generation

Quiz generation should remain unchanged in Step 37.

The evaluator should consume generated quiz fields:

- `question`
- `expected_answer` or `answer`
- `topic`
- `difficulty`
- `skill_tested`

No generation prompt changes are needed for first integration. The generated expected answer is the reference answer for evaluation.

## Connection To Student Answers

The integration point should be after the learner clicks `Check answer`.

The learner answer already exists in Streamlit session state as the value passed to `correct_answer`. Step 37 should route that value into the service adapter before persistence.

Empty answers should continue to be rejected before evaluation.

## UI Behavior Recommendation

Do not add a new UI mode for first integration.

Recommended first UI behavior:

- Keep the existing Quiz Mode answer-checking button.
- Keep current correction display sections.
- Display evaluator-derived status and feedback in the same correction panel.
- Add diagnostic notes only if they are already displayed in the current correction output shape.
- Avoid exposing raw model internals to the learner.

The first UI change should be minimal: the learner should experience this as a better answer check, not a new workflow.

## Service/API Behavior Recommendation

Recommended Step 37 service addition:

```text
evaluate_quiz_answer(...)
```

Suggested location:

```text
services/quiz.py
```

or, if the change grows:

```text
services/answer_evaluation/quiz_adapter.py
```

Recommended function contract:

```text
evaluate_quiz_answer(
    question: dict,
    student_answer: str,
    student_profile: str,
    subject: str | None = None,
) -> dict
```

The function should:

- validate non-empty question and student answer
- extract the expected answer
- build `AnswerEvaluationInput`
- call `AnswerEvaluationService` with `HybridAnswerEvaluator`
- map the result to the existing correction dictionary shape
- not call the LLM
- not change quiz generation

The existing `correct_answer` LLM function can remain available during transition.

## Database And Persistence Considerations

The existing `quiz_results` table can store the first integrated evaluator results without a schema change:

- `score` can store `EvaluationResult.score`
- `topic` can use the evaluated topic
- `feedback` can store JSON containing status, evaluator label, confidence, feedback, diagnosis, missing concepts, and evaluator type

No database migration is required for first integration.

Possible future schema improvement, not Step 37:

```text
Add explicit evaluator_label, evaluator_type, confidence, and missing_concepts columns.
```

For MVP safety, defer that until the service integration is validated.

## Testing Plan

Before integration:

- Confirm frozen benchmark manifest exists and points to v3.
- Keep existing Answer Evaluation contract tests passing.
- Keep existing quiz/correction tests passing.
- Keep database persistence tests passing.

Step 37 unit tests:

- Build `AnswerEvaluationInput` correctly from a generated quiz question.
- Reject empty learner answers before evaluator call.
- Map all six evaluator labels to `correct`, `partial`, or `incorrect`.
- Preserve expected answer and topic in correction-shaped output.
- Include evaluator diagnostics in `diagnostic_notes`.
- Confirm the adapter has no Streamlit dependency.
- Confirm no LLM call is made by the evaluator adapter.

Step 37 integration tests:

- Check one correct quiz answer and persist result.
- Check one missing-concept answer and persist result as partial.
- Check one misconception/incorrect answer and update weak topics.
- Confirm saved `QuizResult.feedback` remains JSON-compatible.
- Confirm Review / Weak Topics still reads saved results.

After integration:

- Run existing quiz tests.
- Run answer evaluation tests.
- Run quiz repository tests.
- Run a focused Streamlit helper test if the UI helper is extracted.

## Files Likely To Change In Step 37

Likely implementation files:

- `services/quiz.py`
- `app.py`

Likely tests:

- `tests/test_quiz.py`
- `tests/test_answer_evaluation_service.py`
- `tests/test_quiz_repository.py`

Possible new file if a separate adapter is cleaner:

- `services/answer_evaluation/quiz_adapter.py`
- `tests/test_answer_evaluation_quiz_adapter.py`

## Files Explicitly Not To Change

Do not change in Step 37 unless a later explicit task says otherwise:

- `training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv`
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`
- `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json`
- `services/answer_evaluation/concept_coverage.py`
- `services/answer_evaluation/hybrid_evaluator.py`
- evaluator thresholds
- aliases
- RAG retrieval logic
- LLM implementation
- database schema
- prompts

## Risks And Mitigations

Risk: evaluator output is less explanatory than the current LLM correction.
Mitigation: keep the existing correction display shape and include concise evaluator feedback plus diagnosis.

Risk: `HybridAnswerEvaluator` semantic behavior depends on local semantic model availability.
Mitigation: keep service construction isolated so fallback behavior is testable and errors do not break Quiz Mode.

Risk: changing persistence semantics can disrupt Review / Weak Topics.
Mitigation: preserve `QuizResult.score`, `topic`, and JSON feedback shape.

Risk: v3 benchmark is imbalanced.
Mitigation: document benchmark limitation and do not use class balance as a UI assumption.

Risk: UI integration could become too large.
Mitigation: first add a service adapter and tests, then make a minimal `app.py` call-site replacement.

## Final Recommendation For Step 37

Implement Answer Evaluation behind a service boundary first.

Recommended Step 37 scope:

1. Add a quiz-answer evaluation adapter that returns the existing correction dictionary shape.
2. Use `AnswerEvaluationService` with `HybridAnswerEvaluator`.
3. Wire Quiz Mode answer checking to the adapter with minimal UI changes.
4. Preserve existing persistence and weak-topic behavior.
5. Keep LLM correction available as a fallback only if needed.
6. Do not change evaluator logic, datasets, aliases, thresholds, prompts, RAG, or database schema.
