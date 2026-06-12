# Tasks

## Phase 0: Foundation

- [x] Create project overview.
- [x] Create agent rules.
- [x] Create workflow guide.
- [x] Create implementation checklist.
- [x] Create setup README.
- [x] Create `.gitignore`.
- [x] Create `requirements.txt`.
- [x] Create base folders.

## Phase 1: Documentation

- [x] Define MVP product requirements in `docs/`.
- [x] Define data model for SQLite.
- [x] Define local storage paths and privacy rules.
- [x] Define test plan.

## Phase 2  Documentation Consistency Review

- [x] Review MVP scope consistency.
- [x] Review required and out-of-scope feature consistency.
- [x] Review supported file type consistency.
- [x] Review tech stack and architecture consistency.
- [x] Review database, ChromaDB, and RAG consistency.
- [x] Review student profile and study mode consistency.
- [x] Review environment, testing, security, and privacy consistency.

## Phase 3: Documentation Optimization

- [x] Remove duplicated project descriptions.
- [x] Remove non-implementation filler.
- [x] Keep MVP scope, stack, modules, data entities, workflows, and tests intact.
- [x] Align documents for agent efficiency.

## Phase 4: Application Skeleton

- [x] Add Streamlit entry point.
- [x] Add configuration module.
- [x] Add SQLite initialization.
- [x] Add repository interfaces.
- [x] Add service module stubs.

## Phase 5: Configuration, Database, and Models

- [x] Define app paths in `config.py`.
- [x] Define supported file extensions.
- [x] Define chunk size and overlap.
- [x] Define default embedding, Ollama, and ChromaDB names.
- [x] Add required local directory creation helper.
- [x] Implement dataclasses from the data model.
- [x] Implement SQLite connection helper with foreign keys.
- [x] Implement SQLite schema initialization.
- [x] Add focused tests for config, models, and database initialization.

## Phase 6: Document Pipeline

- [x] Implement PDF extraction.
- [x] Implement DOCX extraction.
- [x] Implement TXT extraction.
- [x] Implement chunking with metadata.
- [x] Store uploaded file records in SQLite.

## Phase 7: Retrieval

- [x] Load local embedding model.
- [x] Generate embeddings for chunks.
- [x] Store chunks in ChromaDB.
- [x] Retrieve relevant chunks for a question.

## Phase 8: Local LLM Layer

- [x] Implement Ollama response generation.
- [x] Use default model from `config.py`.
- [x] Support model override.
- [x] Handle empty prompt, connection failure, HTTP errors, bad format, and empty response.
- [x] Add focused mocked tests for local LLM behavior.

## Phase 9: RAG Prompt Assembly

- [x] Implement grounded Q&A orchestration.
- [x] Implement level-based answer prompt assembly.
- [x] Add mocked RAG tests without Ollama, ChromaDB, or sentence-transformers.

## Phase 10: Study Workflow

- [x] Implement lesson map generation.

## Phase 11: Quiz Generation and Answer Correction

- [x] Implement quiz generation.
- [x] Implement answer correction.
- [x] Add mocked quiz and correction tests without Ollama, ChromaDB, or sentence-transformers.

## Phase 12: Review Mode and Weak Topic Tracking

- [x] Implement quiz result persistence.
- [x] Implement weak topic persistence and count updates.
- [x] Implement deterministic review summaries.
- [x] Add repository and review service tests.

## Phase 13: Streamlit UI Integration, Step 1

- [x] Initialize local directories and SQLite on app startup.
- [x] Persist and select MVP learner profiles.
- [x] Create and select subjects.
- [x] Upload supported documents to `data/uploads/`.
- [x] Extract text, create chunks, and persist document metadata.
- [x] Show processing status, document summary, and chunk preview.
- [x] Add English and French UI labels with selected language in session state.

## Phase 14: Streamlit UI Integration, Step 2

- [x] Generate embeddings for uploaded document chunks.
- [x] Store chunks and metadata in ChromaDB.
- [x] Show retrieval-ready status and stored chunk count.
- [x] Preserve English and French status/error messages.

## Phase 15: Streamlit UI Integration, Step 3

- [x] Gate Ask Mode behind retrieval-ready documents.
- [x] Connect Ask Mode to grounded RAG answering.
- [x] Display answers and source chunks.
- [x] Preserve English and French Ask Mode labels and errors.

## Phase 16: Validation

- [x] Audit and stabilize document pipeline.
- [x] Add persistent document processing status.
- [x] Add persistent retrieval readiness state.
- [x] Add tests for extraction, chunking, repositories, and retrieval behavior.
- [x] Run dependency, database, compile, and pytest checks.
- [x] Install/check available runtime dependencies individually.
- [x] Validate TXT upload through extraction, chunking, and SQLite persistence.
- [x] Resolve `sentence-transformers` installation blocker.
- [x] Complete TXT upload end-to-end after missing runtime dependencies are installed.
- [x] Check Ollama availability for Ask Mode validation.
- [x] Validate Ask Mode backend through retrieval and prompt construction with one TXT document.
- [x] Complete Ask Mode TXT validation with final Ollama answer after Ollama is installed.
- [x] Validate PDF retrieval through extraction, chunking, embeddings, ChromaDB storage, and vector search.
- [x] Validate DOCX retrieval through extraction, chunking, embeddings, ChromaDB storage, and vector search.
- [x] Test with one secondary school document.
- [x] Test with one university CS document.

## Phase 17: Lesson Map UI Integration

- [x] Gate Lesson Map mode behind retrieval-ready documents.
- [x] Connect Lesson Map mode to the existing lesson map service.
- [x] Display structured lesson map sections and plain text fallback.
- [x] Add English and French Lesson Map UI labels and errors.
- [x] Add focused lesson map tests for profile prompts and empty chunk context.
- [x] Validate Lesson Map UI with one secondary school document and real Ollama output.
- [x] Validate Lesson Map UI with one university CS document and real Ollama output.
- [x] Validate Lesson Map UI locked, success, clear, and Ollama-error states.

## Phase 18: Explanation UI Integration

- [x] Gate Explanation mode behind retrieval-ready documents.
- [x] Connect Explanation mode to grounded retrieval and local LLM generation.
- [x] Scope Explanation retrieval to the current processed document.
- [x] Display generated explanations and source chunks.
- [x] Add English and French Explanation UI labels and errors.
- [x] Add focused tests for explanation prompts, no-context handling, and document-scoped search.
- [x] Validate Explanation UI with one secondary school document and real Ollama output.
- [x] Validate Explanation UI with one university CS document and real Ollama output.
- [x] Validate Explanation UI locked, empty-input, success, clear, and Ollama-error states.

## Phase 19: Quiz Mode UI Integration

- [x] Gate Quiz Mode behind retrieval-ready documents.
- [x] Connect Quiz Mode generation to document-scoped retrieval and local LLM generation.
- [x] Add quiz topic input, quiz size selector, and generation states.
- [x] Display generated quiz questions, answer guides, metadata, and source chunks.
- [x] Add English and French Quiz Mode UI labels and errors.
- [x] Add focused tests for quiz prompt coverage, raw fallback, no-context handling, and document-scoped retrieval.
- [x] Validate Quiz Mode UI with one secondary school document and real Ollama output.
- [x] Validate Quiz Mode UI with one university CS document and real Ollama output.
- [x] Validate Quiz Mode UI locked, empty-topic, success, clear, and Ollama-error states.

## Phase 20: Answer Correction UI Integration

- [x] Add per-question learner answer inputs in Quiz Mode.
- [x] Connect answer checking to grounded quiz correction logic.
- [x] Display correction status, feedback, expected answer, explanation, diagnostics, and next step.
- [x] Preserve generated quiz questions and separate correction feedback per question.
- [x] Clear quiz answer and correction state on new quiz generation and document processing.
- [x] Persist correction results through existing quiz result repository support.
- [x] Add focused tests for structured correction parsing, prompt grounding, empty answers, and persistence.

## Phase 21: Review / Weak Topics Backend Foundation

- [x] Detect weak topics from saved quiz correction results.
- [x] Compute topic-level correct, partial, incorrect, average score, repeated mistake, difficulty, and weakness level signals.
- [x] Generate deterministic focused review content for weak topics.
- [x] Generate deterministic weak-topic mini-quiz questions from weak-topic summaries.
- [x] Add repository helpers for document/profile quiz result retrieval and computed weak-topic persistence.
- [x] Add backend tests for weak-topic scoring, review content, mini-quiz structure, insufficient context, and persistence helpers.

## Phase 22: Review / Weak Topics UI Integration

- [x] Add minimal Review / Weak Topics section to Streamlit.
- [x] Load saved quiz corrections for the current document and learner profile.
- [x] Display detected weak-topic summaries.
- [x] Display focused review content.
- [x] Display weak-topic mini-quiz questions.
- [x] Store generated review output in document/profile-scoped session state.
- [x] Clear generated review output when a new document is processed.
- [x] Add focused helper tests for review payload generation.

## Phase 23: Local Model Configuration

- [x] Switch default Ollama chat model to `qwen3:4b`.
- [x] Add `OLLAMA_MODEL` environment override support.
- [x] Keep Ollama calls isolated in `services/llm.py`.
- [x] Add mocked tests for configured model selection.

## Phase 24: Explanation Reliability

- [x] Add configurable Ollama timeout through `OLLAMA_TIMEOUT_SECONDS`.
- [x] Improve timeout error message with active timeout and override guidance.
- [x] Add concise max-length guidance to explanation prompts.
- [x] Clear stale Explanation output before a new explanation request.
- [x] Add mocked tests for timeout configuration and explanation prompt limits.

## Phase 25: Report Evidence Documentation

- [x] Add AI system evidence document for the final Introduction to AI course report.

## Phase 26: Evaluation Cases Documentation

- [x] Add AI Study Buddy evaluation cases document for MVP AI behavior validation.

## Phase 27: Ask Mode Document-Scoped Retrieval

- [x] Pass the active document id through Ask Mode RAG retrieval while preserving fallback behavior without a document id.

## Phase 28: Ask Mode Insufficient-Context Guard

- [x] Return an insufficient-context response instead of calling the LLM when Ask Mode retrieval has no usable context.

## Phase 29: Demo and Validation Plan

- [x] Add demo and validation plan for final MVP report and presentation readiness.

## Phase 30: Architecture Diagram

- [x] Add GitHub-friendly Mermaid architecture diagram for the current local AI Study Buddy MVP.

## Phase 31: Student Answer Evaluation Contract

- [x] Step 1 completed: Student Answer Evaluation contract created.
- [x] No model integration yet.
- [x] Step 2 completed: baseline similarity evaluator added.
- [x] No UI integration yet.
- [x] Step 3 completed: FeedbackGenerator added.
- [x] Step 4 completed: AnswerEvaluationService added.
- [x] It composes evaluator + feedback generator.
- [x] No UI integration yet.
- [x] Step 5 completed: dataset schema and validation added.
- [x] No model training yet.
- [x] Step 6 completed: prototype CS short-answer dataset created.
- [x] Dataset contains 48 reviewed examples.
- [x] Step 7 completed: baseline metrics script added.
- [x] Prototype dataset evaluated.
- [x] No training yet.
- [x] Step 8 completed: baseline result analysis documented.
- [x] Step 9 completed: semantic baseline comparison added.
- [x] No training yet.
- [x] No UI integration yet.
- [x] Step 9B completed: semantic baseline diagnostics added.
- [x] Semantic model status documented.
- [x] Step 9B environment repair completed.
- [x] sentence-transformers import status documented.
- [x] semantic comparison status documented.
- [x] No training yet.
- [x] No UI integration yet.
- [x] Step 10 completed: semantic comparison analysis documented.
- [x] Step 11 completed: reviewed CS dataset expanded toward 200 examples.
- [x] No training yet.
- [x] No UI integration yet.
- [x] Dataset expanded safely to 240 rows.
- [x] No training yet.
- [x] No UI integration yet.
- [x] Step 12 completed: lexical and semantic baselines re-evaluated on expanded 240-row dataset.
- [x] No training yet.
- [x] No UI integration yet.
- [x] Step 13 completed: Hybrid Evaluator design documented.
- [x] No implementation yet.
- [x] No UI integration yet.
- [x] No training yet.
- [x] Step 14 completed: hybrid evaluator components implemented.
- [x] No UI integration yet.
- [x] No training yet.
- [x] Step 15 completed: hybrid evaluator evaluated against lexical and semantic baselines.
- [x] No UI integration yet.
- [x] No training yet.
- [x] Step 16 completed: hybrid decision logic refined.
- [x] No UI integration yet.
- [x] No training yet.
- [x] Step 17 completed: hybrid decision trace audit documented.
- [x] No evaluator behavior changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 18A completed: evidence-guided hybrid-v2 refinement.
- [x] Trace output centralized in the hybrid evaluator.
- [x] No UI integration.
- [x] No training.
- [x] Step 19 completed: controlled semantic-hybrid arbitration experiment.
- [x] Selected combined semantic-hybrid policy as the default hybrid behavior.
- [x] No UI integration.
- [x] No training.
- [x] Step 20 completed: hybrid evaluator finalized as current best baseline.
- [x] No UI integration yet.
- [x] No training yet.
- [x] Step 21 completed: selected hybrid residual error triage documented.
- [x] No evaluator behavior changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 22A completed: objective controlled hybrid boundary refinement.
- [x] Default hybrid policy updated to misconception_pattern_expansion_v2.
- [x] No UI integration.
- [x] No training.
- [x] Step 23 completed: controlled OFF_TOPIC boundary refinement.
- [x] No default policy change; candidates failed the CORRECT F1 gate.
- [x] No UI integration.
- [x] No training.
- [x] Step 24 completed: correct-preserving OFF_TOPIC arbitration experiment.
- [x] No default policy change; no candidate passed all hard gates.
- [x] No UI integration.
- [x] No training.
- [x] Step 25 completed: semantic environment stabilization and Step 24 cleanup.
- [x] Active Python environment repaired for semantic import and model loading.
- [x] No evaluator decision logic changed.
- [x] No default policy change.
- [x] Fallback-only Step 24/25 metrics documented as non-promotional.
- [x] Step 26 completed: Step 24 OFF_TOPIC candidates revalidated under semantic-enabled conditions.
- [x] Default hybrid policy updated to semantic_correct_margin_guard.
- [x] No UI integration.
- [x] No training.
- [x] Step 27 completed: middle-label separation audit.
- [x] No evaluator behavior changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 28 completed: narrow missing-vs-incorrect boundary refinement.
- [x] No default policy change; candidate failed promotion gates.
- [x] No UI integration.
- [x] No training.
- [x] Step 29 completed: zero-coverage MISSING_KEY_CONCEPT metadata review.
- [x] No evaluator behavior changed.
- [x] No dataset rows changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 30 completed: human review packet prepared for zero-coverage MISSING_KEY_CONCEPT rows.
- [x] No evaluator behavior changed.
- [x] No dataset rows changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 31 completed: human review decisions validated.
- [x] No evaluator behavior changed.
- [x] No dataset rows changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 32 completed: approved human decision implementation plan prepared.
- [x] No evaluator behavior changed.
- [x] No dataset rows changed.
- [x] No aliases changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 33A completed: safe approved label and metadata changes applied to new dataset version only.
- [x] Created `cs_short_answer_dataset_v3.csv` from v2.
- [x] Applied 9 approved label changes.
- [x] Applied 5 approved metadata changes.
- [x] Applied 0 alias changes.
- [x] No evaluator behavior changed.
- [x] No production aliases changed.
- [x] No UI integration.
- [x] No training.
- [x] Step 34 completed: evaluated v3 against v2 without modifying datasets or evaluator logic.
- [x] v2 and v3 row counts and identifiers match.
- [x] Detected 9 label changes, 5 metadata changes, and 0 alias changes.
- [x] Deferred rows remain unchanged.
- [x] Initial Step 34 run had semantic metrics unavailable before the Step 34B offline-local semantic check.
- [x] Initial Step 34 recommendation was superseded by Step 34B semantic-enabled decision gate.
- [x] Step 34B completed: semantic evaluation availability and benchmark freeze decision gate.
- [x] Local semantic model available without downloading new models.
- [x] Semantic v2/v3 metrics produced.
- [x] Freeze decision: freeze v3 now with documented limitations.
- [x] No datasets changed.
- [x] No evaluator, alias, threshold, or application code changed.
- [x] Step 35 completed: v3 frozen as reviewed benchmark with documented limitations.
- [x] Benchmark manifest created with v2/v3 SHA256 hashes.
- [x] v2 preserved as rollback baseline.
- [x] Future dataset changes must create a new dataset version and new freeze step.
- [x] No datasets changed.
- [x] No evaluator, alias, threshold, or application code changed.
- [x] Step 36 completed: Answer Evaluation integration plan designed.
- [x] Integration plan keeps first implementation behind a service boundary.
- [x] No app, UI, RAG, LLM, quiz generation, correction, database, evaluator, dataset, alias, or threshold changes made.
- [x] Step 36B completed: Answer Evaluation integration design hardened for Step 37.
- [x] Exact file-level, function-level, data-contract, fallback, and test design documented.
- [x] No integration implemented.
- [x] No app behavior, UI, RAG, LLM, prompt, quiz generation, correction prompt, database schema, evaluator, dataset, alias, threshold, or benchmark changes made.
- [x] Step 37 completed: Answer Evaluation integration implemented behind the planned service boundary.
- [x] Added `services/answer_evaluation/quiz_adapter.py` for quiz input construction, evaluator label mapping, correction payload mapping, and service orchestration.
- [x] Integrated adapter into `app.py::render_quiz_output` before the existing correction persistence flow.
- [x] Preserved existing `services.quiz.correct_answer(...)` fallback when adapter-based evaluation fails.
- [x] Preserved existing UI correction payload keys and SQLite persistence contract; no database schema change introduced.
- [x] Added focused adapter and app-flow tests for success, fallback, and empty-answer behavior.
- [x] No datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, quiz generation, database schema, architecture docs, or final report docs changed.
- [x] Step 38 completed: validated the end-to-end integrated quiz answer evaluation workflow.
- [x] Added focused end-to-end integration validation tests for adapter success, fallback, empty answer, missing reference, persistence, weak-topic tracking, UI contract, runtime import safety, schema stability, and protected file hashes.
- [x] Documented Step 38 validation results in `docs/answer_evaluation_end_to_end_validation.md`.
- [x] Added machine-readable validation summary at `training/answer_evaluation/analysis/integration_validation/end_to_end_validation_summary.json`.
- [x] Confirmed no database schema migration was introduced.
- [x] Confirmed no datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, or quiz generation logic were changed.
- [x] Step 39 completed: faithful integrated architecture documentation created for the full AI Study Buddy MVP plus Answer Evaluation subsystem.
- [x] Created `training/answer_evaluation/analysis/architecture/architecture_truth_inventory.json` to classify runtime, evidence-only, future, limited, and not-found components.
- [x] Created `docs/ai_study_buddy_integrated_architecture.md` covering the runtime MVP, adapter integration, evaluation evidence system, data contracts, workflows, diagrams, limitations, ADR summary, and future extension points.
- [x] Added documentation tests in `tests/test_integrated_architecture_documentation.py`.
- [x] Confirmed benchmark artifacts are documented as evidence-only, not runtime dependencies.
- [x] Confirmed trained classifier and browser-driven Streamlit E2E validation are documented as not current implemented runtime features.
- [x] No application behavior, runtime source code, datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, quiz generation, or database schema changed.
- [x] Step 39B completed: GitHub repository documentation refreshed for portfolio presentation.
- [x] Updated `README.md` as the main GitHub landing page with overview, motivation, features, tech stack, setup, run commands, demo flow, tests, limitations, roadmap, and portfolio highlights.
- [x] Created `docs/PROJECT_OVERVIEW.md`, `docs/SETUP.md`, `docs/DEMO_GUIDE.md`, and `docs/DOCUMENTATION_INDEX.md`.
- [x] Added `tests/test_github_documentation.py` to guard key README and documentation claims.
- [x] Preserved faithfulness boundaries: no production deployment, auth, cloud infrastructure, trained classifier, browser-driven E2E validation, runtime benchmark usage, diagnostic schema columns, context-aware evaluation, flashcards, or LLM document summarization claimed.
- [x] No application behavior, runtime source code, datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, quiz generation, or database schema changed.
- [x] Step 40A completed: Final AI Evaluation Report plan designed.
- [x] Created `docs/final_ai_evaluation_report_plan.md` aligned with the teacher's required structure and assessment criteria.
- [x] Planned a smooth academic narrative covering project scoping, data pipeline, model strategy, architecture integration, evaluation, deployment design, reflection, portfolio presentation, limitations, and future work.
- [x] Included required benchmark and validation metrics, evidence mapping, allowed claims, forbidden claims, transition strategy, and recommended figures/tables.
- [x] Added documentation tests in `tests/test_final_ai_evaluation_report_plan.py`.
- [x] No application behavior, architecture documentation, datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, quiz generation, or database schema changed.
- [x] Step 40B completed: full Final AI Evaluation Report written.
- [x] Created `docs/final_ai_evaluation_report.md` covering the end-to-end AI Study Buddy project from problem selection through deployment-aware portfolio presentation.
- [x] Included the required teacher sections: project scoping, data pipeline, model selection/training strategy, evaluation/iteration, deployment design, reflection, and portfolio presentation.
- [x] Included required benchmark metrics, integration validation evidence, Mermaid diagrams, rubric alignment, limitations, and future work.
- [x] Added `tests/test_final_ai_evaluation_report.py` to verify report structure, metrics, diagrams, faithfulness boundaries, limitations, and forbidden-claim safety.
- [x] No application behavior, runtime source code, GitHub docs, architecture docs, datasets, benchmark manifest, evaluator logic, thresholds, aliases, prompts, RAG, LLM, quiz generation, or database schema changed.
- [x] Step 40: final AI Evaluation Report.
