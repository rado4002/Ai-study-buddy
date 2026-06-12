# Answer Evaluation Integration Design Hardening

## Purpose Of Step 36B

Step 36B turns the Step 36 integration plan into an implementation-ready design for Step 37.

This step is planning only. It does not implement integration and does not modify `app.py` behavior, UI behavior, RAG code, LLM code, prompt code, quiz generation logic, correction prompt logic, database schema, evaluator logic, datasets, aliases, thresholds, or benchmark files.

## Current Quiz Workflow Based On Actual Code

Quiz generation starts in [app.py](../app.py) in `render_quiz_mode(profile, document_result)`.

Current call order:

1. `main()` calls `render_quiz_mode(profile, result)`.
2. `render_quiz_mode` checks `document_result["retrieval_ready"]`.
3. The learner enters a quiz topic through `st.text_input`.
4. The learner clicks `st.button(t("generate_quiz"))`.
5. `render_quiz_mode` calls `clear_quiz_answer_state(document_result.get("document_id"))`.
6. `render_quiz_mode` calls `services.quiz.generate_grounded_quiz(...)`.
7. `generate_grounded_quiz` embeds the quiz topic with `embed_query`.
8. `generate_grounded_quiz` retrieves document-scoped chunks with `search_chunks`.
9. `generate_grounded_quiz` calls `generate_quiz`.
10. `generate_quiz` builds the prompt with `build_quiz_prompt`, calls `generate_response`, and parses output with `parse_quiz_response`.
11. `generate_grounded_quiz` adds `sources`, `profile`, and `document_id` to the quiz dictionary.
12. `render_quiz_mode` stores the quiz in `st.session_state["last_quiz"]`.
13. `render_quiz_mode` calls `render_quiz_output(quiz, profile, document_result)`.

Student answers are received in `app.py` in `render_quiz_output`.

Current answer-check call order:

1. `render_quiz_output` loops through `quiz["questions"]`.
2. It renders each `question` inside a Streamlit expander.
3. It creates a text area with key `quiz_answer_{document_id}:{index}`.
4. The learner clicks `st.button(t("check_answer"))`.
5. The code reads `learner_answer = st.session_state.get(answer_key, "").strip()`.
6. If the answer is empty, it shows `st.warning(t("empty_quiz_answer"))` and does not call correction.
7. If the answer is non-empty, it calls `services.quiz.correct_answer(...)`.
8. `correct_answer` validates non-empty question and student answer.
9. `correct_answer` builds a correction prompt with `build_correction_prompt`.
10. `correct_answer` calls `generate_response`.
11. `correct_answer` parses the LLM correction with `parse_correction_response`.
12. `render_quiz_output` stores the returned correction in `st.session_state["quiz_corrections"]`.
13. `render_quiz_output` calls `save_answer_correction(...)`.
14. `save_answer_correction` creates a `QuizResult` and calls `save_quiz_result`.
15. `save_answer_correction` calls `update_weak_topic_from_incorrect_answer`.
16. `render_quiz_output` calls `render_correction_feedback` when the correction exists.

Correction persistence happens in [app.py](../app.py) in `save_answer_correction`.

Repository persistence happens in [repositories/quiz_repository.py](../repositories/quiz_repository.py) through:

- `save_quiz_result(result, conn=None, db_path=None)`
- `update_weak_topic_from_incorrect_answer(result, ...)`
- `upsert_weak_topic(topic, ...)`

Correction results are shown in [app.py](../app.py) in `render_correction_feedback`, which displays:

- `status`
- `what_went_well`
- `what_is_missing_or_confused`
- `expected_answer`
- `explanation`
- `recommended_next_step`
- `diagnostic_notes`

## Exact Current Data Structures

### Quiz Question Object

Quiz questions are dictionaries produced by `services.quiz.parse_quiz_response`.

Expected keys:

```text
question: str
question_type: str
expected_answer: str
answer: str
difficulty: str
skill_tested: str
source_relevance: str
topic: str
```

Some parsed or fallback quiz outputs may omit values or contain empty strings. `app.py` already falls back from `expected_answer` to `answer` when displaying and correcting.

### Student Answer Input

Student answer source:

```text
st.session_state[f"quiz_answer_{document_id}:{index}"].strip()
```

The current app blocks empty student answers before calling correction.

### Reference Answer / Expected Answer Source

Current source:

```text
question.get("expected_answer") or question.get("answer")
```

This field is required by `AnswerEvaluationInput`. If missing, Step 37 must use the existing `correct_answer` fallback instead of constructing invalid input.

### Correction Result Object

The current correction dictionary is created by `services.quiz.parse_correction_response`.

Expected keys:

```text
status: correct | partial | incorrect
is_correct: bool
feedback: str
what_went_well: str
what_is_missing_or_confused: str
expected_answer: str
correct_answer: str
explanation: str
recommended_next_step: str
diagnostic_notes: str
topic: str
raw_response: str
```

`render_correction_feedback` only requires the visible fields. `save_answer_correction` requires `status`, `expected_answer`, and optionally `topic`.

### Repository Persistence Input

`save_answer_correction` builds a `models.QuizResult`:

```text
id: None
document_id: int(document_result["document_id"])
profile_id: int(profile.id)
question: question.get("question", "")
expected_answer: correction expected_answer or question expected_answer or question answer or ""
student_answer: learner_answer
score: QUIZ_STATUS_SCORES[status]
topic: correction topic or question topic or question skill_tested or "Quiz answer"
feedback: correction_feedback_text(correction, question)
created_at: None
```

`database.py` stores this in `quiz_results` with columns:

```text
document_id
profile_id
question
expected_answer
student_answer
score
topic
feedback
created_at
```

### Existing Status Values

`app.py` defines:

```text
correct -> 1.0
partial -> 0.5
incorrect -> 0.0
```

`services.quiz.STATUS_SCORES` uses the same values for weak-topic analysis.

## Exact Proposed Integration Point

Step 37 should call Answer Evaluation in [app.py](../app.py) inside `render_quiz_output`.

Exact location:

```text
inside the Check answer button handler,
after learner_answer is stripped and checked for emptiness,
before corrections[correction_key] is assigned,
before save_answer_correction(...) is called
```

The current code block calls:

```python
correction = correct_answer(
    question=question.get("question", ""),
    expected_answer=question.get("expected_answer") or question.get("answer"),
    student_answer=learner_answer,
    context=quiz.get("sources") or (document_result or {}).get("chunks", []),
    student_profile=profile.name if profile else quiz.get("profile", ""),
)
```

Step 37 should replace or wrap that call with a service adapter call. The integration must remain after student answer submission, before correction persistence, behind a service/adapter boundary, and outside quiz generation, RAG, and prompt generation.

## Exact Adapter Design

Recommended new file:

```text
services/answer_evaluation/quiz_adapter.py
```

### `build_answer_evaluation_input_from_quiz(...)`

Purpose: Build `AnswerEvaluationInput` from the generated quiz question and learner answer.

Input parameters:

```text
question: dict
student_answer: str
student_profile: str | None = None
subject: str | None = None
```

Return value:

```text
AnswerEvaluationInput
```

Error behavior:

- Raise `QuizError` or `ValueError` if `question["question"]` is empty.
- Raise `QuizError` or `ValueError` if `expected_answer` and `answer` are both empty.
- Raise `QuizError` or `ValueError` if `student_answer` is empty.

Logic type: pure logic.

Evaluator call: no.

### `map_evaluation_label_to_quiz_status(...)`

Purpose: Convert the six Answer Evaluation labels to the existing quiz status values.

Input parameters:

```text
label: EvaluationLabel | str
```

Return value:

```text
"correct" | "partial" | "incorrect"
```

Mapping:

```text
CORRECT -> correct
PARTIALLY_CORRECT -> partial
MISSING_KEY_CONCEPT -> partial
MISCONCEPTION -> incorrect
INCORRECT -> incorrect
OFF_TOPIC -> incorrect
```

Error behavior:

- Unknown labels must map to `incorrect`.
- Unknown labels should be recorded in diagnostic notes by the payload mapper.

Logic type: pure logic.

Evaluator call: no.

### `map_evaluation_result_to_correction_payload(...)`

Purpose: Convert `EvaluationResult` into the existing correction dictionary shape used by `app.py`.

Input parameters:

```text
evaluation_result: EvaluationResult
question: dict
student_answer: str
unknown_label: bool = False
```

Return value:

```text
dict compatible with render_correction_feedback and save_answer_correction
```

Required output keys:

```text
status
is_correct
feedback
what_went_well
what_is_missing_or_confused
expected_answer
correct_answer
explanation
recommended_next_step
diagnostic_notes
topic
raw_evaluation
```

Error behavior:

- Missing optional result fields produce empty strings or empty lists.
- Mapping failure should raise an exception so the caller can fall back to the existing `correct_answer` path.

Logic type: pure logic.

Evaluator call: no.

### `evaluate_quiz_answer(...)`

Purpose: Orchestrate input construction, local Answer Evaluation, and correction-payload mapping.

Input parameters:

```text
question: dict
student_answer: str
student_profile: str | None = None
subject: str | None = None
service: AnswerEvaluationService | None = None
```

Return value:

```text
correction-shaped dict
```

Error behavior:

- If input construction fails, raise a controlled exception so `app.py` can preserve existing fallback.
- If evaluator construction fails, raise a controlled exception so `app.py` can preserve existing fallback.
- If evaluation fails, raise a controlled exception so `app.py` can preserve existing fallback.

Logic type: orchestrator.

Evaluator call: yes, through `AnswerEvaluationService`.

Recommended service construction:

```text
AnswerEvaluationService(evaluator=HybridAnswerEvaluator())
```

Do not change `HybridAnswerEvaluator` defaults in Step 37.

## Exact Data Contract

| Field | Source In Current App | Required | Fallback If Missing | Example |
| --- | --- | --- | --- | --- |
| `question` | `question.get("question", "")` in `render_quiz_output` | Yes | Use existing LLM correction fallback or show correction failure | `Why does binary search need sorted input?` |
| `reference_answer` | `question.get("expected_answer") or question.get("answer")` | Yes | Use existing LLM correction fallback | `Sorted input lets each comparison discard one half safely.` |
| `student_answer` | `st.session_state.get(answer_key, "").strip()` | Yes | Existing empty-answer warning, no adapter call | `Because the list is ordered.` |
| `subject` | Not currently passed to `render_quiz_output` | No | `None` unless Step 37 safely threads subject name | `Computer Science` |
| `topic` | `question.get("topic") or question.get("skill_tested")` | No | `"Quiz answer"` | `Binary Search` |
| `difficulty` | `question.get("difficulty")` | No | `None` | `medium` |
| `learning_level` | `profile.name if profile else quiz.get("profile", "")` | No | `None` or empty string | `University CS` |

Ambiguity: subject name is selected in the sidebar, but `render_quiz_output` currently receives only `profile` and `document_result`, not `subject`. Step 37 should keep `subject` optional unless it safely threads the value through a small call signature change.

Ambiguity: generated quiz questions do not include a dedicated `key_concepts` field. Step 37 must not invent key concepts.

## Exact Output Mapping

### Label To Status

```text
CORRECT -> correct
PARTIALLY_CORRECT -> partial
MISSING_KEY_CONCEPT -> partial
MISCONCEPTION -> incorrect
INCORRECT -> incorrect
OFF_TOPIC -> incorrect
unknown -> incorrect
```

### Score Mapping

For Step 37, preserve existing persistence behavior:

```text
app.py save_answer_correction uses QUIZ_STATUS_SCORES[status]
```

That means the persisted score remains:

```text
correct: 1.0
partial: 0.5
incorrect: 0.0
```

`EvaluationResult.score` may be included in `raw_evaluation` or `diagnostic_notes`, but Step 37 should not require a database schema change to persist it separately.

### Feedback Mapping

Recommended mapping:

```text
correction["feedback"] = EvaluationResult.feedback
correction["explanation"] = EvaluationResult.diagnosis or EvaluationResult.feedback
```

### Missing Concepts Mapping

Recommended mapping:

```text
correction["what_is_missing_or_confused"] = ", ".join(EvaluationResult.missing_concepts)
```

If there are no missing concepts:

```text
"" for correct answers
EvaluationResult.diagnosis for non-correct answers
```

### Confidence Mapping

Recommended mapping:

```text
diagnostic_notes includes confidence, evaluator_type, label, similarity, missing concepts, and misconception flag
raw_evaluation includes structured fields
```

Confidence is not persisted in a dedicated column in Step 37.

### Persisted Now

`correction_feedback_text` currently persists:

```text
status
question_type
difficulty
skill_tested
source_reference
source_relevance
what_went_well
what_is_missing_or_confused
expected_answer
explanation
recommended_next_step
diagnostic_notes
```

Step 37 can use these existing fields without database schema changes.

### Not Persisted Yet

Do not add dedicated database columns in Step 37 for:

```text
evaluator_label
evaluator_type
confidence
similarity
missing_concepts
misconception_detected
```

These may be embedded in existing JSON feedback as a safe interim format.

## Failure And Fallback Behavior

The app must not crash.

Failure rules for Step 37:

- If Answer Evaluation raises an exception, call existing `services.quiz.correct_answer`.
- If `reference_answer` is missing, call existing `services.quiz.correct_answer`.
- If question text is missing, preserve current controlled error behavior or fall back to `correct_answer` only if it can validate.
- If student answer is empty, keep the existing `st.warning(t("empty_quiz_answer"))` path and do not call the adapter.
- If evaluator returns an unknown label, map to `incorrect` and include an unknown-label diagnostic.
- If the semantic model is unavailable, rely on `HybridAnswerEvaluator` internal fallback behavior; if evaluation fails anyway, call existing `correct_answer`.
- If adapter mapping fails, call existing `correct_answer` and do not persist partial adapter output.

The safest fallback is the current LLM correction flow because it already exists, is tested, and returns the correction-shaped dictionary expected by `app.py`.

## Complexity Control Rules

Step 37 must not do the following:

- no database schema migration
- no new dataset version
- no evaluator tuning
- no alias changes
- no threshold changes
- no prompt rewrite
- no RAG changes
- no quiz generation changes
- no major UI redesign
- no architecture documentation yet
- no benchmark manifest rewrite
- no direct evaluator construction inside Streamlit UI code if an adapter can own it

## Step 37 Implementation Checklist

### Definitely Change

- `services/answer_evaluation/quiz_adapter.py`: add the adapter boundary and mapping functions.
- `tests/test_answer_evaluation_quiz_adapter.py`: test adapter construction, mapping, fallback-triggering errors, and payload shape.
- `app.py`: minimally route the existing Check Answer block through the adapter, with fallback to `correct_answer`.

### Possibly Change

- `services/quiz.py`: only if Step 37 chooses to expose `evaluate_quiz_answer` there instead of a separate adapter.
- `tests/test_quiz.py`: only if a public quiz service function is added or the existing correction tests need a compatibility assertion.
- `tests/test_quiz_repository.py`: only if feedback JSON content changes enough to need persistence coverage.
- `tests/test_answer_evaluation_service.py`: only if service construction for hybrid evaluation needs a focused assertion.

### Must Not Change

- `training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv`: rollback baseline must remain unchanged.
- `training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv`: frozen reviewed benchmark must remain unchanged.
- `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json`: Step 37 is not a freeze step.
- `services/answer_evaluation/concept_coverage.py`: no alias or concept matching changes.
- `services/answer_evaluation/hybrid_evaluator.py`: no evaluator behavior changes.
- `prompts.py`: no correction prompt rewrite.
- `services/rag.py`: no retrieval changes.
- `services/llm.py`: no LLM behavior changes.
- `database.py`: no schema migration.

## Step 37 Test Plan

Required tests:

- Adapter input construction from a full quiz question.
- Adapter input construction uses `answer` when `expected_answer` is missing.
- Missing reference answer triggers fallback behavior.
- Empty student answer is rejected before evaluator call.
- Label-to-status mapping covers all six labels.
- Unknown label maps to `incorrect` with diagnostic note.
- Evaluation result maps to correction payload with existing visible keys.
- Missing concepts are represented in `what_is_missing_or_confused`.
- Confidence, evaluator type, label, and similarity appear in diagnostic output or `raw_evaluation`.
- Evaluator exception fallback preserves existing `correct_answer` path.
- App answer-check flow still works when evaluator is unavailable.
- Existing quiz generation tests remain passing.
- Existing answer evaluation service tests remain passing.
- Existing quiz repository tests remain passing.
- Database schema is unchanged.
- v2 and v3 datasets are unchanged.
- `concept_coverage.py` and `hybrid_evaluator.py` are unchanged.

## Step 37 Acceptance Criteria

Step 37 is complete only when:

- A learner can submit a quiz answer.
- Answer Evaluation is called through the adapter only.
- Existing quiz generation still works.
- Existing persistence still works.
- Current UI does not break.
- Mapped status is saved correctly.
- Evaluator diagnostics are preserved in an existing-safe field or intentionally not persisted yet.
- Fallback path works.
- No database schema migration is introduced.
- No dataset, alias, threshold, prompt, RAG, LLM, or evaluator logic changes are made.
- All relevant tests pass.

## Open Questions / Blockers

- Subject name is not currently passed to `render_quiz_output`; Step 37 should keep `subject` optional unless it makes a small, tested call signature change.
- Generated quiz questions do not expose explicit key concepts; Step 37 must not infer or invent them.
- Current persistence stores score from status, not from `EvaluationResult.score`; Step 37 should preserve this unless the project owner explicitly approves a persistence semantics change.
- The current LLM correction path uses source context, while Answer Evaluation uses question/reference/student answer only. If context-aware evaluator behavior is needed later, that is outside Step 37.

## Final Recommendation For Step 37

Proceed to Step 37 only after this hardening plan is accepted.

Implement the adapter first, test it independently, then make the smallest possible `app.py` call-site change in `render_quiz_output`. Keep the existing `correct_answer` path as fallback, preserve the existing correction payload shape, and do not change datasets, evaluator logic, aliases, thresholds, prompts, RAG, LLM, quiz generation, or database schema.
