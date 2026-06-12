# Final AI Evaluation Report Plan

## 1. Report Thesis

The final report should argue that AI Study Buddy demonstrates "The AI Developer's Toolkit: Building an End-to-End Project Portfolio" by showing the complete process of selecting a practical learning problem, scoping a local-first MVP, building a document-processing and RAG pipeline, using local LLM generation for study support, integrating an Answer Evaluation subsystem through an adapter boundary, validating the integrated workflow, and presenting the work as an honest portfolio project.

The central thesis:

> AI Study Buddy is an end-to-end AI application portfolio project because it connects problem scoping, local document processing, retrieval-augmented generation, local LLM output, grounded quiz generation, adapter-based answer evaluation, benchmark evidence, integration validation, and deployment-aware design into one coherent local-first system, while clearly distinguishing implemented runtime behavior from evidence-only artifacts and future extensions.

The final report must be academic and evidence-based. It should not claim production deployment, a trained/fine-tuned classifier, browser-driven Streamlit E2E validation, runtime benchmark usage, dedicated evaluator diagnostic database columns, persisted `EvaluationResult.score`, or context-aware answer evaluation.

## 2. Final Report Table Of Contents

1. Executive Summary
2. Introduction: AI Developer's Toolkit And Project Context
3. Project Selection & Scoping
4. Data Pipeline
5. Model Selection & Training Strategy
6. System Architecture & Integration
7. Evaluation & Iteration
8. Deployment Design
9. Reflection: Course Concepts Applied
10. Portfolio Presentation
11. Limitations
12. Future Work
13. Conclusion

This structure follows the teacher's required sections while adding architecture, limitations, and portfolio framing needed for a faithful final report.

## 3. Section-By-Section Plan

### Executive Summary

Purpose: Briefly summarize the project, the technical approach, the validation outcome, and the honest deployment status.

Key points to cover:

- AI Study Buddy is a local-first Streamlit MVP for learning from uploaded PDF, DOCX, and TXT documents.
- Runtime system includes document extraction, chunking, embeddings, ChromaDB retrieval, RAG prompting, Ollama generation, grounded quiz generation, Answer Evaluation, SQLite persistence, and weak-topic review.
- Answer Evaluation is integrated through `services/answer_evaluation/quiz_adapter.py`.
- Benchmark v3 is frozen as evaluation evidence, not runtime logic.
- Deployment is designed for local execution, not production cloud release.

Evidence/documents to use:

- `docs/ai_study_buddy_integrated_architecture.md`
- `training/answer_evaluation/analysis/architecture/architecture_truth_inventory.json`
- `docs/answer_evaluation_end_to_end_validation.md`

Metrics to include: one compact sentence mentioning v3 benchmark freeze and semantic-enabled hybrid improvement from `0.575000` to `0.612500`.

Transition from previous section: None.

Transition to next section: Move from summary to course framing by explaining why the project is a useful vehicle for documenting an AI developer workflow.

Teacher requirement addressed: All required sections at summary level.

Assessment criteria addressed: Clarity, Integration, Practical Insight.

### Introduction: AI Developer's Toolkit And Project Context

Purpose: Frame the report around the teacher's question: documenting the complete process of creating an AI application from problem selection through deployment design.

Key points to cover:

- The project is not just an app demo; it is a portfolio artifact showing engineering process.
- The report follows problem selection, data pipeline, model strategy, integration, evaluation, deployment design, reflection, and portfolio presentation.
- The application is intentionally local-first and free-first.

Evidence/documents to use:

- `WORKFLOW.md`
- `TASKS.md`
- `docs/ai_study_buddy_integrated_architecture.md`

Metrics to include: None required.

Transition from previous section: Expand the executive summary into the academic framing and rubric alignment.

Transition to next section: After explaining the report lens, introduce the problem that motivated the project.

Teacher requirement addressed: Overall course process and project documentation.

Assessment criteria addressed: Clarity, Practical Insight.

### Project Selection & Scoping

Purpose: Explain why the learning-support problem was selected and how the MVP scope was constrained.

Key points to cover:

- Learners need grounded support from their own documents rather than generic AI answers.
- The MVP focuses on local document study, not cloud SaaS or production multi-user infrastructure.
- Supported inputs are PDF, DOCX, and TXT only.
- Non-goals include auth, payments, mobile, OCR, video, YouTube, voice, paid APIs, and cloud deployment.
- Scoping choices reduce privacy risk and implementation complexity.

Evidence/documents to use:

- `WORKFLOW.md`
- `TASKS.md`
- `docs/ai_study_buddy_integrated_architecture.md`
- architecture truth inventory

Metrics to include: None required.

Transition from previous section: The introduction establishes the developer process; this section explains the first developer decision: choosing a valuable but bounded problem.

Transition to next section: Once the problem is scoped around local documents, the next question is how those documents become usable AI context.

Teacher requirement addressed: Project Selection & Scoping.

Assessment criteria addressed: Originality, Practical Insight, Clarity.

### Data Pipeline

Purpose: Describe the runtime data path and the benchmark/evaluation data path without mixing them.

Key points to cover:

- Runtime data pipeline: uploaded files, extraction, chunking, embeddings, ChromaDB storage, retrieval.
- Evaluation data pipeline: v2 benchmark baseline, v3 reviewed benchmark, manifest hashes, evaluation scripts.
- Explain cleaning and augmentation in the evidence system through reviewed label/metadata changes rather than claiming model training data production.
- State clearly that benchmark datasets are evidence-only and not runtime logic.

Evidence/documents to use:

- `docs/ai_study_buddy_integrated_architecture.md`
- `docs/answer_evaluation_dataset_v3_evaluation.md`
- `docs/answer_evaluation_benchmark_freeze.md`
- `docs/answer_evaluation_benchmark_freeze_decision_gate.md`
- `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json`

Metrics to include:

- v2 rows: `240`
- v3 rows: `240`
- label changes: `9`
- metadata changes: `5`
- alias changes: `0`
- deferred rows unchanged: `14`
- v3 limitation: reviewed but imbalanced, with `MISSING_KEY_CONCEPT = 31` and `INCORRECT = 49`

Transition from previous section: The scope centers on uploaded learning materials, so the report now follows how documents and benchmark evidence are processed.

Transition to next section: With the data paths defined, the report can justify the model and architecture choices used to turn data into learning behavior.

Teacher requirement addressed: Data Pipeline: collection, cleaning, augmentation, applying ML fundamentals.

Assessment criteria addressed: Technical Depth, Clarity, Practical Insight.

### Model Selection & Training Strategy

Purpose: Justify the actual model choices and training status honestly.

Key points to cover:

- Runtime generation uses local Ollama through `services/llm.py`.
- Retrieval uses local sentence-transformers embeddings and ChromaDB.
- Answer Evaluation uses the existing hybrid evaluator and optional semantic evaluation path as implemented.
- No trained/fine-tuned classifier currently exists.
- The project uses benchmark-driven evaluation rather than supervised model training in the current implementation.
- Future trained classifier work should be labeled as future extension only.

Evidence/documents to use:

- `docs/ai_study_buddy_integrated_architecture.md`
- architecture truth inventory
- `services/answer_evaluation` evidence referenced by the architecture document
- benchmark freeze and dataset evaluation docs

Metrics to include:

- Lexical accuracy: `0.308333 -> 0.316667`
- Lexical macro F1: `0.185776 -> 0.186295`
- Semantic accuracy: `0.408333 -> 0.429167`
- Semantic macro F1: `0.325924 -> 0.333376`
- Semantic-enabled hybrid accuracy: `0.575000 -> 0.612500`
- Semantic-enabled hybrid macro F1: `0.553076 -> 0.575056`

Transition from previous section: The data pipeline prepares document context and benchmark evidence; this section explains the local models and evaluators selected to use that data.

Transition to next section: After model choices are justified individually, the report should show how they are integrated into one system.

Teacher requirement addressed: Model Selection & Training.

Assessment criteria addressed: Technical Depth, Practical Insight, Clarity.

### System Architecture & Integration

Purpose: Explain the actual integrated architecture and how the original MVP and Answer Evaluation subsystem work together.

Key points to cover:

- Streamlit UI is the runtime boundary in `app.py`.
- Business logic is in `services/`; persistence is in `repositories/` and SQLite.
- RAG connects document chunks to explanation, Q&A, lesson map, and quiz generation.
- Quiz answer checking calls the Answer Evaluation adapter after empty-answer validation.
- The adapter converts quiz dictionaries into `AnswerEvaluationInput` and maps `EvaluationResult` into the existing correction payload.
- Existing LLM correction remains fallback.
- Existing UI and persistence contracts were preserved.

Evidence/documents to use:

- `docs/ai_study_buddy_integrated_architecture.md`
- architecture truth inventory
- `docs/answer_evaluation_integration_design_hardening.md`
- `docs/answer_evaluation_end_to_end_validation.md`
- `tests/test_answer_evaluation_quiz_adapter.py`
- `tests/test_answer_evaluation_end_to_end_integration.py`

Metrics to include: None required beyond optional validation checklist counts.

Transition from previous section: The model strategy section explains parts; this section explains the composition of those parts into a working application.

Transition to next section: Once integration is described, the report should evaluate whether the integrated system behaves correctly and safely.

Teacher requirement addressed: Integration across project stages; also supports Model Selection and Evaluation.

Assessment criteria addressed: Integration, Technical Depth, Clarity.

### Evaluation & Iteration

Purpose: Present the testing, benchmark evidence, failure modes, and iteration decisions.

Key points to cover:

- Unit and integration tests validate adapter behavior, fallback behavior, empty answers, persistence, weak-topic tracking, and documentation truthfulness.
- Step 38 validated end-to-end integrated workflow at function level.
- Benchmark v3 was reviewed and frozen with documented limitations.
- v2 remains rollback baseline.
- Known limitations are documented rather than hidden.
- The app has no browser-driven Streamlit E2E validation yet.

Evidence/documents to use:

- `docs/answer_evaluation_end_to_end_validation.md`
- integration validation summary JSON
- `docs/answer_evaluation_benchmark_freeze.md`
- `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json`
- `docs/answer_evaluation_dataset_v3_evaluation.md`
- `docs/answer_evaluation_benchmark_freeze_decision_gate.md`
- relevant tests listed in the architecture evidence map

Metrics to include:

- All dataset and evaluator comparison metrics listed in Section 7 of this plan.
- Status-to-score mapping: `correct -> 1.0`, `partial -> 0.5`, `incorrect -> 0.0`.

Transition from previous section: Architecture shows intended flow; evaluation shows whether that flow holds under success and failure scenarios.

Transition to next section: After validating the local MVP, the report should discuss realistic deployment design without claiming deployment completion.

Teacher requirement addressed: Evaluation & Iteration.

Assessment criteria addressed: Technical Depth, Integration, Practical Insight.

### Deployment Design

Purpose: Discuss deployment-aware design realistically, without claiming production deployment.

Key points to cover:

- Current deployment target is local execution with Streamlit, SQLite, ChromaDB, sentence-transformers, and Ollama.
- UI is implemented, but production deployment is not.
- API design can be discussed as a future packaging option around existing service boundaries, not as implemented.
- Scalability considerations include local storage limits, model loading, ChromaDB persistence, lack of auth, and no multi-user concurrency design.
- Privacy benefit: uploaded documents, embeddings, and learner answers remain local by default.

Evidence/documents to use:

- architecture document
- architecture truth inventory
- `WORKFLOW.md`
- validation document runtime/model-loading notes

Metrics to include: None required.

Transition from previous section: Evaluation proves the MVP is coherent locally; deployment design explains what would be needed to move beyond local use.

Transition to next section: Deployment constraints lead naturally into reflection on engineering tradeoffs and course concepts.

Teacher requirement addressed: Deployment Design: API design, user interface, scalability considerations.

Assessment criteria addressed: Practical Insight, Clarity, Integration.

### Reflection: Course Concepts Applied

Purpose: Connect implementation decisions to course concepts and lessons learned.

Key points to cover:

- Problem framing and MVP scoping.
- Data cleaning and benchmark discipline.
- Embeddings, vector retrieval, RAG, prompt grounding, and local LLM behavior.
- Evaluation metrics, macro F1, class imbalance, fallback design, and failure-mode handling.
- Software engineering concepts: adapter boundaries, contracts, testing, validation, and documentation.

Evidence/documents to use:

- `TASKS.md`
- `WORKFLOW.md`
- architecture doc
- benchmark and validation docs

Metrics to include: Selected metrics only, used as examples of evaluation learning.

Transition from previous section: Deployment design exposes the practical tradeoffs; reflection interprets those tradeoffs as course learning.

Transition to next section: Reflection on learning then becomes material for presenting the project as a portfolio artifact.

Teacher requirement addressed: Reflection.

Assessment criteria addressed: Practical Insight, Originality, Clarity.

### Portfolio Presentation

Purpose: Explain how the work should be showcased to employers or reviewers.

Key points to cover:

- Present the app as a local-first AI study assistant, not a production SaaS platform.
- Showcase artifacts: architecture doc, benchmark freeze evidence, validation docs, tests, and final report.
- Highlight technical competencies: RAG, local LLM integration, data pipeline, evaluation, adapter integration, SQLite persistence, and honest limitation tracking.
- Include a demo path: upload supported document, process it, ask question, generate quiz, answer quiz, show correction and weak-topic review.

Evidence/documents to use:

- architecture doc
- Step 38 validation doc
- tests
- `TASKS.md`
- this final report plan

Metrics to include: Brief benchmark metrics table, not too much detail.

Transition from previous section: The reflection explains what was learned; portfolio presentation explains how that learning is communicated externally.

Transition to next section: A strong portfolio also states limitations openly, so the next section documents what the project does not yet do.

Teacher requirement addressed: Portfolio Presentation.

Assessment criteria addressed: Originality, Clarity, Practical Insight.

### Limitations

Purpose: Prevent overclaiming and make the report credible.

Key points to cover:

- No production deployment, auth, cloud scaling, or multi-user readiness.
- No trained/fine-tuned classifier.
- No browser-driven Streamlit E2E validation.
- Benchmark v3 is reviewed but imbalanced.
- Benchmark is evidence-only and not runtime logic.
- No dedicated evaluator diagnostic database columns.
- `EvaluationResult.score` is not persisted in a dedicated column.
- No context-aware evaluator.
- No standalone flashcards or LLM document summarization if not supported by truth inventory.

Evidence/documents to use:

- architecture document limitations
- architecture truth inventory
- validation document
- benchmark freeze document

Metrics to include:

- `MISSING_KEY_CONCEPT = 31`, `INCORRECT = 49` class imbalance.

Transition from previous section: Portfolio presentation is stronger when it includes an honest boundary around what has and has not been built.

Transition to next section: Limitations should lead to realistic future work, not exaggerated claims.

Teacher requirement addressed: Evaluation, Deployment Design, Reflection.

Assessment criteria addressed: Clarity, Practical Insight.

### Future Work

Purpose: Identify next steps while clearly labeling them as not current implementation.

Key points to cover:

- Browser-driven Streamlit E2E validation.
- Optional subject threading into answer evaluation.
- Dedicated evaluator diagnostic persistence.
- Context-aware evaluator using retrieved document context.
- Semantic model packaging strategy.
- Future trained/fine-tuned classifier.
- UI refinements for diagnostics.
- Deployment packaging.

Evidence/documents to use:

- architecture document future extension points
- architecture truth inventory

Metrics to include: None required.

Transition from previous section: Limitations define the gaps; future work turns those gaps into a responsible roadmap.

Transition to next section: The conclusion should return to the thesis and explain why the project still satisfies the end-to-end portfolio goal.

Teacher requirement addressed: Deployment Design, Reflection, Portfolio Presentation.

Assessment criteria addressed: Practical Insight, Clarity.

### Conclusion

Purpose: Close the report by restating the project's contribution and its truthful status.

Key points to cover:

- AI Study Buddy demonstrates an end-to-end AI developer process from scoping to local deployment design.
- The project integrates document processing, RAG, local LLM generation, quiz generation, Answer Evaluation, validation, and benchmark evidence.
- The final report should emphasize truthful claims and reproducible evidence.

Evidence/documents to use:

- all major evidence sources, summarized rather than repeated.

Metrics to include: Optional one-sentence recap of benchmark and validation evidence.

Transition from previous section: Future work looks forward; the conclusion returns to what has been accomplished now.

Transition to next section: None.

Teacher requirement addressed: Full teacher question.

Assessment criteria addressed: Clarity, Integration, Practical Insight.

## 4. Teacher Requirement Mapping

| Teacher-required section | Planned report section or subsection |
|---|---|
| Project Selection & Scoping | `Project Selection & Scoping`; also introduced in `Introduction` |
| Data Pipeline: collection, cleaning, augmentation, applying ML fundamentals | `Data Pipeline`; benchmark review metrics in `Evaluation & Iteration` |
| Model Selection & Training: justify choice of architecture and training process | `Model Selection & Training Strategy`; honest note that no trained/fine-tuned classifier exists |
| Evaluation & Iteration: comprehensive testing and addressing failure modes | `Evaluation & Iteration`; `Limitations`; validation and benchmark evidence |
| Deployment Design: API design, user interface, scalability considerations | `Deployment Design`; future API packaging clearly labeled as future |
| Reflection: lessons learned and how course concepts were applied at each stage | `Reflection: Course Concepts Applied` |
| Portfolio Presentation: how to showcase this work to employers | `Portfolio Presentation` |

## 5. Assessment Criteria Mapping

| Criterion | Weight | How the final report will satisfy it |
|---|---:|---|
| Technical Depth | 30% | Explain extraction, chunking, embeddings, ChromaDB retrieval, RAG, Ollama generation, quiz generation, Answer Evaluation contracts, benchmark metrics, SQLite persistence, and weak-topic tracking with evidence. |
| Integration | 25% | Show how the original MVP and Answer Evaluation subsystem are connected through the adapter while preserving UI, fallback, and persistence contracts. |
| Originality | 20% | Frame the project as a local-first study assistant that combines learner document grounding, quiz generation, answer evaluation, benchmark discipline, and portfolio-ready evidence. |
| Clarity | 15% | Use the teacher's structure, diagrams, tables, claim boundaries, and smooth transitions rather than disconnected task notes. |
| Practical Insight | 10% | Discuss tradeoffs: local-first privacy, no production deployment yet, no trained classifier yet, benchmark imbalance, fallback-first safety, and future deployment work. |

## 6. Evidence Map For The Final Report

| Major claim | Evidence source |
|---|---|
| Runtime MVP includes local document processing, RAG, Ollama generation, quiz generation, persistence, and weak-topic review | `docs/ai_study_buddy_integrated_architecture.md`; architecture truth inventory |
| Answer Evaluation is integrated through an adapter boundary | `docs/ai_study_buddy_integrated_architecture.md`; `services/answer_evaluation/quiz_adapter.py` as cited by architecture docs; `tests/test_answer_evaluation_quiz_adapter.py` |
| Existing LLM correction fallback remains available | `docs/answer_evaluation_end_to_end_validation.md`; `tests/test_answer_evaluation_end_to_end_integration.py`; architecture doc |
| Existing persistence contract is preserved | Step 38 validation doc; integration validation summary JSON; quiz repository tests |
| Weak-topic tracking still works | Step 38 validation doc; `tests/test_answer_evaluation_end_to_end_integration.py`; architecture doc |
| v3 benchmark is frozen reviewed evidence | `docs/answer_evaluation_benchmark_freeze.md`; `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json` |
| v2 remains rollback baseline | `training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json`; benchmark freeze doc |
| Benchmark is evidence-only, not runtime dependency | architecture doc; architecture truth inventory; benchmark freeze doc |
| v3 metrics improved but benchmark remains limited by imbalance | `docs/answer_evaluation_dataset_v3_evaluation.md`; `docs/answer_evaluation_benchmark_freeze_decision_gate.md` |
| No trained/fine-tuned classifier currently exists | architecture truth inventory; architecture document limitations |
| No browser-driven Streamlit E2E validation currently exists | architecture truth inventory; architecture document limitations; Step 38 validation doc |
| No production deployment/auth/cloud infrastructure exists | architecture document; architecture truth inventory |
| Project followed incremental workflow | `WORKFLOW.md`; `TASKS.md` |

## 7. Metrics To Include

Dataset integrity and review metrics:

- v2 rows: `240`
- v3 rows: `240`
- label changes: `9`
- metadata changes: `5`
- alias changes: `0`
- deferred rows unchanged: `14`
- v3 limitation: reviewed but imbalanced, with `MISSING_KEY_CONCEPT = 31` and `INCORRECT = 49`

Evaluator comparison metrics:

- Lexical accuracy: `0.308333 -> 0.316667`
- Lexical macro F1: `0.185776 -> 0.186295`
- Semantic accuracy: `0.408333 -> 0.429167`
- Semantic macro F1: `0.325924 -> 0.333376`
- Semantic-enabled hybrid accuracy: `0.575000 -> 0.612500`
- Semantic-enabled hybrid macro F1: `0.553076 -> 0.575056`

Persistence and scoring contract:

- `correct -> 1.0`
- `partial -> 0.5`
- `incorrect -> 0.0`

## 8. Claims Allowed

The final report may claim:

- A local-first MVP is implemented.
- PDF, DOCX, and TXT document upload is implemented.
- Document extraction, chunking, local embeddings, ChromaDB storage, and RAG retrieval are implemented.
- Ollama-backed local LLM generation is implemented.
- Grounded lesson map, explanation, Q&A, and quiz generation are implemented.
- Quiz answer checking is integrated with Answer Evaluation through `services/answer_evaluation/quiz_adapter.py`.
- The adapter maps Answer Evaluation results into the existing correction payload contract.
- Existing LLM correction fallback is preserved and validated.
- SQLite quiz persistence is preserved.
- Weak-topic tracking is validated for incorrect and partial results.
- Frozen benchmark v3 is evidence-only.
- v2 is kept as rollback baseline.
- Integration validation is function-level, not browser-driven.
- The project is deployment-aware for local execution but not production deployed.

## 9. Claims Forbidden

The final report must not claim:

- A trained/fine-tuned classifier is implemented.
- Production deployment is completed.
- Cloud scalability is implemented.
- Browser-driven Streamlit E2E validation is completed.
- The benchmark is used at runtime.
- Dedicated evaluator diagnostic database columns exist.
- `EvaluationResult.score` is persisted in a dedicated database column.
- Context-aware answer evaluation is implemented.
- Standalone flashcards are implemented if not supported by the architecture truth inventory.
- LLM document summarization is implemented if not supported by the architecture truth inventory.
- Paid APIs, auth, payments, cloud hosting, mobile, OCR, voice, video, or YouTube processing are implemented.

## 10. Smooth Transition Strategy

- Introduction to Project Selection: move from the course question to the specific learner problem chosen for the portfolio.
- Project Selection to Data Pipeline: explain that a document-grounded learning problem requires a pipeline that turns uploaded materials into retrievable context.
- Data Pipeline to Model Selection: after showing how data is prepared, justify which local models and evaluators use that data.
- Model Selection to System Integration: shift from individual model choices to how those choices are composed in the Streamlit MVP.
- Integration to Evaluation: state that integration claims need evidence, then introduce tests, benchmarks, and failure-mode validation.
- Evaluation to Deployment Design: use validation results to discuss what is ready for local use and what would be needed for production.
- Deployment Design to Reflection: connect deployment constraints to lessons about privacy, scope control, model operations, and practical engineering.
- Reflection to Portfolio Presentation: turn lessons learned into portfolio talking points and demo flow.
- Portfolio Presentation to Limitations/Future Work: explain that a credible portfolio includes boundaries and a roadmap.
- Future Work to Conclusion: return to the thesis and summarize what the current project proves now.

## 11. Recommended Figures And Tables

- System architecture diagram.
- RAG pipeline diagram.
- Answer Evaluation integration diagram.
- Runtime vs evidence-only separation diagram.
- Benchmark lifecycle diagram.
- Metrics comparison table.
- Validation checklist table.
- Teacher requirement mapping table.
- Assessment criteria mapping table.
- Limitations and future work table.
- Portfolio presentation checklist.

## 12. Final Report Tone And Style Guide

The final report should be:

- academic
- clear
- evidence-based
- realistic
- honest about limitations
- practical
- aligned with the teacher's rubric
- understandable to a teacher evaluating an AI developer toolkit project

The final report should avoid:

- overclaiming
- vague AI hype
- unsupported future claims
- disconnected task-list writing
- excessive implementation detail without explaining why it matters

## 13. Recommendation For Step 40B

Step 40B should write the full Final AI Evaluation Report only after this plan is reviewed and accepted. The full report should follow this plan closely, use the listed evidence, include the required metrics, and preserve the claim boundaries between implemented runtime behavior, validation evidence, limitations, and future work.
