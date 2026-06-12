# AI Study Buddy Integrated Architecture

## 1. Purpose

This document describes the actual integrated AI Study Buddy system after Step 38 validation. It covers the original local-first MVP, the Answer Evaluation subsystem, the adapter-based integration between them, and the benchmark/evaluation evidence system.

This is faithful architecture documentation, not a future roadmap disguised as current behavior. Claims below are grounded in code, tests, generated artifacts, or existing project documents.

Step 39 is documentation only. No application behavior or runtime source code change is required for this architecture documentation step.

## 2. Project Scope

### Runtime MVP

The runtime MVP is a local Streamlit application backed by local SQLite, local file uploads, local sentence-transformers embeddings, local ChromaDB vector storage, and local Ollama generation.

Implemented runtime capabilities include:

- profile and subject selection
- PDF/DOCX/TXT upload
- text extraction, chunking, embedding, and ChromaDB storage
- document-scoped retrieval
- grounded ask mode
- grounded explanations
- lesson map generation
- grounded quiz generation
- learner answer checking
- SQLite quiz result persistence
- weak-topic tracking and review generation

### Answer Evaluation Runtime Integration

Answer Evaluation is integrated only through `services/answer_evaluation/quiz_adapter.py`. The Streamlit quiz answer flow calls the adapter first after empty-answer validation. If adapter evaluation fails, the existing LLM correction path remains the fallback.

### Benchmark/Evaluation Evidence System

The benchmark and training/evaluation scripts under `training/answer_evaluation/` are evidence-only artifacts. They are not runtime dependencies of `app.py` or the quiz answer-check flow. `cs_short_answer_dataset_v3.csv` is the frozen reviewed benchmark; `cs_short_answer_dataset_v2.csv` is the rollback baseline.

### Future Extensions

Future work is explicitly labeled in this document. Current architecture does not include a trained/fine-tuned classifier, browser-driven Streamlit E2E validation, cloud deployment, auth, production multi-user infrastructure, dedicated evaluator diagnostic tables, or context-aware evaluation.

## 3. What The System Currently Does

The system currently lets a learner select a profile and subject, upload a supported document, process it into chunks, embed those chunks, store them in ChromaDB, and use retrieved document context for learning modes.

The implemented study modes are:

- lesson map generation from processed document context
- grounded explanation generation from retrieved chunks
- grounded Q&A from retrieved chunks
- grounded quiz generation from retrieved chunks
- quiz answer checking through Answer Evaluation adapter with LLM correction fallback
- weak-topic review from saved quiz correction history

The quiz answer evaluation flow is validated by `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_answer_evaluation_quiz_adapter.py`, and `docs/answer_evaluation_end_to_end_validation.md`.

## 4. What The System Does Not Yet Do

Current limitations and non-goals:

- No dedicated database columns exist for evaluator diagnostics.
- `EvaluationResult.score` is not persisted in a dedicated column; quiz persistence stores mapped quiz score only.
- `raw_evaluation` is available in the correction payload but is not stored as a dedicated database field.
- Generated quiz questions do not include an explicit `key_concepts` field.
- Subject is optional in `AnswerEvaluationInput` and is not passed into `render_quiz_output` answer evaluation.
- No browser-driven Streamlit E2E validation is present; Step 38 used function-level Streamlit harnesses.
- No trained/fine-tuned classifier implementation exists.
- No production deployment, authentication, payments, cloud hosting, mobile app, or production multi-user infrastructure exists.
- No OCR, YouTube, video, voice, or image upload pipeline exists.
- No context-aware evaluator is implemented; the adapter passes quiz question, reference answer, learner answer, optional profile, optional subject, topic, and difficulty.
- No database schema migration was introduced for Answer Evaluation integration.
- No standalone flashcard feature was found.
- No LLM document summarization feature was found; the UI document summary is metadata/status display.

## 5. Architecture Principles

- Local-first MVP: user files, extracted text, embeddings, ChromaDB data, and SQLite data remain local by default.
- Minimal integration: Step 37 integrated Answer Evaluation through a small adapter instead of rewriting the quiz flow.
- Adapter boundary: `quiz_adapter.py` owns conversion between quiz dictionaries and Answer Evaluation contracts.
- Fallback-first safety: existing `services.quiz.correct_answer` remains available if adapter evaluation fails.
- Preserve existing UI contract: correction payload keys consumed by `render_correction_feedback` are preserved.
- Preserve existing persistence contract: `quiz_results` schema and status-to-score mapping are unchanged.
- Benchmark as evidence, not runtime dependency: frozen datasets and benchmark manifests do not drive app runtime behavior.
- Versioned dataset discipline: v3 is frozen; future dataset changes require a new version and freeze step.
- No unnecessary complexity: no new schema, classifier, deployment layer, or UI redesign was added for integration.

## 6. Main Components

| Component | Responsibility | Input | Output | Runtime/Evidence | Important files | Tests/evidence | Current limitations |
|---|---|---|---|---|---|---|---|
| Streamlit UI | Orchestrates learner flow, upload, modes, answer checking, and rendering | User selections, uploads, text inputs | UI state, persisted records, rendered feedback | Runtime | `app.py` | `tests/test_answer_evaluation_end_to_end_integration.py` | No browser-driven Streamlit E2E suite |
| Document processing pipeline | Save upload, extract text, chunk pages, embed chunks, store vectors | PDF/DOCX/TXT file, profile, subject | Document record, chunks, embeddings, ChromaDB entries | Runtime | `app.py`, `text_extractor.py`, `chunker.py`, `embeddings.py`, `vector_store.py` | `tests/test_text_extractor.py`, `tests/test_chunker.py`, `tests/test_embeddings.py`, `tests/test_vector_store.py` | No OCR; fixed-size chunking |
| RAG/retrieval layer | Retrieve grounded context for Q&A, explanations, and quiz generation | Query/topic, document id | Source chunks and prompts | Runtime | `services/rag.py`, `services/vector_store.py`, `prompts.py` | `tests/test_rag.py` | No reranker |
| LLM service | Call local Ollama generate endpoint | Prompt | Text response | Runtime | `services/llm.py` | `tests/test_llm.py` | Requires local Ollama/model |
| Quiz service | Generate, parse, correct, and review quiz data | Context, profile, topic, correction data | Quiz dicts, correction dicts, weak-topic summaries | Runtime | `services/quiz.py`, `prompts.py` | `tests/test_quiz.py` | Quiz questions lack explicit key concepts |
| Answer Evaluation quiz adapter | Convert quiz answers to Answer Evaluation input and map results back to correction payload | Quiz question dict, student answer, optional profile/subject | Correction-shaped dict | Runtime | `services/answer_evaluation/quiz_adapter.py` | `tests/test_answer_evaluation_quiz_adapter.py` | Does not invent key concepts |
| Answer Evaluation service | Compose evaluator and feedback generation | `AnswerEvaluationInput` | `EvaluationResult` | Runtime | `answer_evaluation_service.py`, `feedback_generator.py` | `tests/test_answer_evaluation_service.py` | Default service alone uses similarity evaluator unless caller injects another evaluator |
| Hybrid evaluator | Combine similarity, optional semantic evaluator, concepts, misconceptions, and policy rules | `AnswerEvaluationInput` | `EvaluationResult` plus trace when requested | Runtime | `hybrid_evaluator.py` | `tests/test_hybrid_evaluator.py` | No key concepts from generated quiz questions by default |
| Similarity evaluator | Compute lexical similarity; optionally semantic similarity if configured | Reference answer, student answer | Similarity-based `EvaluationResult` | Runtime, optional semantic evidence use | `similarity_evaluator.py` | `tests/test_similarity_evaluator.py`, `tests/test_semantic_baseline_diagnostics.py` | Semantic model not used by default constructor |
| LLM correction fallback | Preserve previous correction path if adapter evaluation fails | Question, expected answer, learner answer, context, profile | Correction dict parsed from LLM text | Runtime | `app.py`, `services/quiz.py`, `prompts.py` | `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_quiz.py` | Requires local Ollama |
| SQLite persistence | Persist local app entities and quiz history | Dataclass values | SQLite rows | Runtime | `database.py`, `models.py`, `repositories/*.py` | `tests/test_database.py`, `tests/test_quiz_repository.py` | No evaluator-specific schema |
| Quiz repository | Save/list quiz results and weak topics | `QuizResult`, filter ids | Quiz history, weak-topic rows | Runtime | `repositories/quiz_repository.py` | `tests/test_quiz_repository.py` | Local SQLite only |
| Weak-topic tracking | Track non-perfect quiz answers and generate review payloads | Saved quiz results | Weak-topic counts, focused review, mini-quiz | Runtime | `app.py`, `services/quiz.py`, `repositories/quiz_repository.py` | `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_app_review.py`, `tests/test_review.py` | Not an advanced dashboard |
| Benchmark/evaluation artifacts | Preserve evaluation evidence and frozen benchmark decisions | Offline datasets and scripts | Metrics, manifests, docs | Evaluation-only | `training/answer_evaluation/`, `docs/answer_evaluation_benchmark_freeze.md` | `tests/test_answer_evaluation_benchmark_freeze.py` | Not runtime logic |

## 7. Runtime Workflows

### A. Document Learning Flow

1. User selects profile and subject in `app.py`.
2. User uploads PDF, DOCX, or TXT.
3. `process_document` saves the file under `data/uploads`.
4. `services.text_extractor` validates and extracts text.
5. `services.chunker.chunk_pages` creates metadata-rich chunks.
6. `services.embeddings.embed_texts` generates local sentence-transformers embeddings.
7. `services.vector_store.add_chunks` stores chunks in local ChromaDB.
8. The document row is marked `retrieval_ready`.
9. Study modes can retrieve context for lesson maps, explanations, Q&A, quizzes, and review.

### B. Quiz Generation Flow

1. `app.py::render_quiz_mode` receives quiz topic and size.
2. It calls `services.quiz.generate_grounded_quiz`.
3. `generate_grounded_quiz` embeds the quiz topic.
4. It retrieves document-scoped chunks from ChromaDB.
5. It builds a profile-aware grounded quiz prompt.
6. `services.llm.generate_response` calls local Ollama.
7. `services.quiz.parse_quiz_response` parses question dictionaries.
8. `app.py::render_quiz_output` displays questions and source chunks.

### C. Quiz Answer Evaluation Flow

1. Learner enters an answer.
2. `app.py::render_quiz_output` strips the answer.
3. Empty answers stop with the existing warning.
4. Non-empty answers call `services.answer_evaluation.quiz_adapter.evaluate_quiz_answer`.
5. The adapter builds `AnswerEvaluationInput`.
6. The adapter constructs `AnswerEvaluationService(evaluator=HybridAnswerEvaluator())` unless a service is injected.
7. `AnswerEvaluationService` calls `HybridAnswerEvaluator`.
8. The adapter maps `EvaluationResult` to the existing correction payload.
9. `corrections[correction_key]` receives the correction.
10. `save_answer_correction` persists a `QuizResult`.
11. `update_weak_topic_from_incorrect_answer` updates weak-topic tracking for scores below 1.0.
12. `render_correction_feedback` renders the payload.

### D. Fallback Flow

1. Adapter input construction or evaluator execution raises an exception.
2. `app.py::render_quiz_output` catches it inside the spinner block.
3. The existing `services.quiz.correct_answer` path is called.
4. `correct_answer` builds the correction prompt and calls local Ollama.
5. `parse_correction_response` returns a correction-shaped payload.
6. The existing save/render flow continues.

If both adapter evaluation and fallback correction fail, the existing outer exception handling reports `correction_failure`.

## 8. Diagrams

### High-Level Component Diagram

```mermaid
flowchart TD
    UI[Streamlit UI app.py]
    Upload[PDF/DOCX/TXT upload]
    Extract[Text extraction]
    Chunk[Chunking]
    Embed[Local embeddings]
    Chroma[Local ChromaDB]
    RAG[RAG retrieval]
    Ollama[Local Ollama LLM]
    Quiz[Quiz service]
    Adapter[Answer Evaluation quiz adapter]
    AES[AnswerEvaluationService]
    Hybrid[HybridAnswerEvaluator]
    SQLite[(SQLite)]
    Weak[Weak-topic tracking]

    UI --> Upload --> Extract --> Chunk --> Embed --> Chroma
    UI --> RAG --> Chroma
    RAG --> Ollama
    UI --> Quiz
    Quiz --> Chroma
    Quiz --> Ollama
    UI --> Adapter --> AES --> Hybrid
    Adapter --> UI
    UI --> SQLite
    SQLite --> Weak
```

### Runtime Learning Workflow

```mermaid
flowchart LR
    A[User selects profile and subject] --> B[Upload supported document]
    B --> C[Save to data/uploads]
    C --> D[Extract text]
    D --> E[Chunk with metadata]
    E --> F[Embed chunks locally]
    F --> G[Store in ChromaDB]
    G --> H[Document retrieval_ready]
    H --> I[Ask mode / explanation / lesson map / quiz / review]
```

### Quiz Answer Evaluation Sequence

```mermaid
sequenceDiagram
    participant Learner
    participant App as app.py render_quiz_output
    participant Adapter as quiz_adapter
    participant Service as AnswerEvaluationService
    participant Hybrid as HybridAnswerEvaluator
    participant DB as SQLite quiz_results

    Learner->>App: Submit answer
    App->>App: Strip and reject empty answer
    App->>Adapter: evaluate_quiz_answer(question, answer, profile)
    Adapter->>Adapter: Build AnswerEvaluationInput
    Adapter->>Service: evaluate_answer(input)
    Service->>Hybrid: evaluate(input)
    Hybrid-->>Service: EvaluationResult
    Service-->>Adapter: EvaluationResult with feedback
    Adapter-->>App: Correction payload
    App->>DB: save_answer_correction
    App->>App: render_correction_feedback
```

### Fallback Behavior Sequence

```mermaid
sequenceDiagram
    participant Learner
    participant App as app.py render_quiz_output
    participant Adapter as quiz_adapter
    participant Quiz as services.quiz.correct_answer
    participant LLM as local Ollama

    Learner->>App: Submit non-empty answer
    App->>Adapter: evaluate_quiz_answer
    Adapter--xApp: Exception
    App->>Quiz: correct_answer(question, expected, answer, context, profile)
    Quiz->>LLM: correction prompt
    LLM-->>Quiz: correction text
    Quiz-->>App: Correction payload
    App->>App: Existing save/render flow
```

### Runtime vs Evaluation Evidence Separation

```mermaid
flowchart TB
    subgraph Runtime
        UI[app.py]
        Adapter[quiz_adapter.py]
        Eval[Answer Evaluation service/evaluators]
        DB[(SQLite)]
        Vector[(ChromaDB)]
        LLM[Ollama]
    end

    subgraph EvidenceOnly[Evaluation evidence only]
        V3[cs_short_answer_dataset_v3.csv frozen benchmark]
        V2[cs_short_answer_dataset_v2.csv rollback baseline]
        Manifest[benchmark manifest]
        Scripts[training/evaluation scripts]
        Docs[benchmark/evaluation docs]
    end

    UI --> Adapter --> Eval
    UI --> DB
    UI --> Vector
    UI --> LLM
    Scripts --> V2
    Scripts --> V3
    Scripts --> Manifest
    Docs --> Manifest
```

### Persistence/Data Flow

```mermaid
flowchart TD
    Correction[Correction payload]
    Save[save_answer_correction]
    Result[QuizResult dataclass]
    QR[(quiz_results table)]
    WeakUpdate[update_weak_topic_from_incorrect_answer]
    WT[(weak_topics table)]
    Review[weak-topic review payload]

    Correction --> Save
    Save --> Result
    Result --> QR
    Result --> WeakUpdate
    WeakUpdate --> WT
    QR --> Review
    WT --> Review
```

## 9. Data Contracts

### A. Quiz Question Contract

Parsed/generated quiz questions may include:

- `question`
- `question_type`
- `expected_answer`
- `answer`
- `difficulty`
- `skill_tested`
- `source_relevance`
- `topic`

`expected_answer` and `answer` both appear because older quiz parsing and newer structured quiz parsing are supported.

### B. AnswerEvaluationInput Contract

Defined in `services/answer_evaluation/models.py`:

- `question`
- `reference_answer`
- `student_answer`
- `subject` optional
- `topic` optional
- `difficulty` optional
- `learning_level` optional

`question`, `reference_answer`, and `student_answer` are required non-empty strings.

### C. Correction Payload Contract

The adapter returns a correction dictionary compatible with existing rendering and persistence:

- `status`
- `is_correct`
- `feedback`
- `what_went_well`
- `what_is_missing_or_confused`
- `expected_answer`
- `correct_answer`
- `explanation`
- `recommended_next_step`
- `diagnostic_notes`
- `topic`
- `raw_evaluation`

The fallback correction parser returns the same core shape and uses `raw_response` instead of `raw_evaluation`.

### D. Persistence Contract

`quiz_results` columns:

- `id`
- `document_id`
- `profile_id`
- `question`
- `expected_answer`
- `student_answer`
- `score`
- `topic`
- `feedback`
- `created_at`

Status-to-score mapping in `app.py`:

- `correct` -> `1.0`
- `partial` -> `0.5`
- `incorrect` -> `0.0`

The compact persisted `feedback` JSON includes selected UI fields and diagnostic notes; it does not add evaluator-specific columns.

## 10. Benchmark And Evaluation Architecture

`training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv` is the frozen reviewed benchmark. It is evidence-only and not runtime logic.

`training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv` is the rollback baseline. It is also evidence-only and not runtime logic.

The benchmark manifest at `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json` stores:

- frozen benchmark name and path
- rollback dataset path
- v2/v3 SHA256 hashes
- row count
- label distribution
- freeze decision
- metric summaries
- known limitations

Known benchmark limitations:

- v3 is reviewed but imbalanced: `MISSING_KEY_CONCEPT` has 31 rows and `INCORRECT` has 49 rows.
- v2 remains the rollback baseline and should not be overwritten.
- Future alias changes are not included in this frozen benchmark.
- Future dataset changes require a new dataset version and a new freeze step.
- Benchmark freezing did not change evaluator logic.

Training/evaluation scripts under `training/answer_evaluation/` are offline analysis tools. They are not imported by the runtime quiz answer-check flow.

## 11. Runtime Safety

- Importing `app.py` does not eagerly load `sentence_transformers`; this is validated by `tests/test_answer_evaluation_end_to_end_integration.py`.
- The default quiz adapter path constructs `HybridAnswerEvaluator()` with `SimilarityAnswerEvaluator(use_semantic_model=False)`.
- Semantic model loading is optional in `SimilarityAnswerEvaluator` and only attempted when `use_semantic_model=True`.
- Adapter failure falls back to existing `services.quiz.correct_answer`.
- Empty learner answers are rejected before adapter or fallback calls.
- Missing reference answers cause controlled adapter failure and then fallback.
- Database schema is unchanged after integration.
- Step 38 protected file hash checks confirmed datasets, benchmark manifest, evaluator logic, prompts, RAG, LLM, database, and quiz generation files were unchanged.

## 12. Evidence Map

| Claim | Status | Evidence files | Evidence tests | Limitation |
|---|---|---|---|---|
| Answer Evaluation is integrated through adapter | Validated | `app.py`, `quiz_adapter.py` | `tests/test_answer_evaluation_quiz_adapter.py`, `tests/test_answer_evaluation_end_to_end_integration.py` | Integration is quiz-answer only |
| Existing LLM correction fallback remains available | Validated | `app.py`, `services/quiz.py` | `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_quiz.py` | Depends on local Ollama |
| Existing persistence contract is preserved | Validated | `database.py`, `app.py`, `repositories/quiz_repository.py` | `tests/test_quiz_repository.py`, `tests/test_answer_evaluation_end_to_end_integration.py` | No evaluator-specific columns |
| v3 is frozen reviewed benchmark | Evidence-only | `cs_short_answer_dataset_v3.csv`, benchmark manifest, `docs/answer_evaluation_benchmark_freeze.md` | `tests/test_answer_evaluation_benchmark_freeze.py` | v3 is imbalanced |
| Benchmark is evidence, not runtime dependency | Evidence-only | `training/answer_evaluation/`, `app.py` imports | `tests/test_answer_evaluation_end_to_end_integration.py` protected hash checks | Runtime does not load benchmark files |
| Weak-topic tracking still works | Validated | `app.py`, `repositories/quiz_repository.py`, `services/quiz.py` | `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_quiz_repository.py` | Local deterministic tracking only |
| Database schema unchanged | Validated | `database.py` | `tests/test_answer_evaluation_end_to_end_integration.py`, `tests/test_database.py` | No evaluator diagnostic table |
| No prompt/RAG/LLM changes were made | Validated | `prompts.py`, `services/rag.py`, `services/llm.py` | `tests/test_answer_evaluation_end_to_end_integration.py` protected hash checks | Hash validation is Step 38 evidence |
| App import does not eagerly load semantic model | Validated | `app.py`, `similarity_evaluator.py`, `hybrid_evaluator.py` | `tests/test_answer_evaluation_end_to_end_integration.py` | Embedding pipeline still loads sentence-transformers during document processing/query embedding |
| Trained classifier exists | Not implemented | `models.py` enum only; analysis scripts mention future classifier | None | No classifier class/model/training loop/runtime integration found |
| Browser-driven E2E validation exists | Not implemented | `docs/answer_evaluation_end_to_end_validation.md` | None | Step 38 used function-level harnesses |

## 13. Architecture Decision Record Summary

### ADR 1: Use Adapter Boundary Instead Of Direct UI-Evaluator Coupling

Decision: `app.py` calls `evaluate_quiz_answer` in `quiz_adapter.py`, not evaluator classes directly.

Reason: Keeps UI flow stable and isolates contract mapping.

### ADR 2: Preserve Correction Payload Contract

Decision: Adapter output keeps existing correction dictionary fields.

Reason: Avoids UI rewrite and persistence changes.

### ADR 3: Preserve Database Schema

Decision: No new Answer Evaluation columns or tables were added.

Reason: Step 37/38 required minimal integration and existing persistence compatibility.

### ADR 4: Use Fallback To Existing LLM Correction

Decision: Adapter failures fall back to `services.quiz.correct_answer`.

Reason: Keeps answer checking safe if the new evaluator path fails.

### ADR 5: Freeze Benchmark Before Integration

Decision: v3 was frozen before runtime integration.

Reason: Establishes evidence discipline before changing app behavior.

### ADR 6: Validate Integration Before Architecture Documentation

Decision: Step 38 validated the integrated flow before this Step 39 architecture doc.

Reason: Documentation should describe verified behavior, not intended behavior.

### ADR 7: Keep Benchmark Separate From Runtime Logic

Decision: Frozen datasets and manifest remain evaluation-only artifacts.

Reason: Runtime app should not depend on benchmark files.

### ADR 8: Defer Persistence Expansion

Decision: Do not add evaluator diagnostics columns yet.

Reason: Existing MVP persistence is sufficient for current UI and weak-topic tracking.

### ADR 9: Defer Context-Aware Evaluator

Decision: Current evaluator receives question/reference/student answer fields, not retrieved document context.

Reason: Step 37 implemented the planned adapter integration only.

### ADR 10: Defer Trained Classifier

Decision: No trained/fine-tuned classifier is part of current runtime.

Reason: Existing analysis marks classifier work as future planning, not implemented behavior.

## 14. Future Extension Points

Future work, not current architecture:

- browser-driven Streamlit E2E validation
- optional subject threading into `evaluate_quiz_answer`
- dedicated evaluator diagnostic persistence
- persistence of `EvaluationResult.score` and structured `raw_evaluation`
- context-aware evaluator using retrieved document context
- semantic model packaging strategy
- future trained/fine-tuned classifier
- UI refinements for evaluator diagnostics
- deployment packaging for local installation
- explicit key-concept generation in quiz questions
- standalone flashcards, if still desired
- standalone LLM document summarization, if still desired

## 15. Final Recommendation

The project is ready for Step 40: Final AI Evaluation Report. The actual integrated architecture is now documented across the runtime MVP, Answer Evaluation subsystem, adapter integration, benchmark/evaluation evidence system, current limitations, and future extension points.
