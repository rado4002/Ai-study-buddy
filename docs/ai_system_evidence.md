# AI System Evidence

This document summarizes evidence that the AI Study Buddy MVP implements an end-to-end local AI learning workflow. It is intended as supporting material for the final Introduction to AI course report.

For a visual summary of the implemented local architecture, see `docs/architecture_diagram.md`.

## 1. Data Pipeline

- Upload and processing are handled in `app.py`.
  - The Streamlit UI accepts only PDF, DOCX, and TXT files using `SUPPORTED_FILE_TYPES` from `config.py`.
  - Uploaded files are saved locally under `data/uploads/` through `safe_upload_path()` and `process_document()`.
- Text extraction is implemented in `services/text_extractor.py`.
  - PDF: `extract_pdf_pages()` uses PyMuPDF (`fitz`) and keeps page numbers when readable text exists.
  - DOCX: `extract_docx_text()` reads paragraph text with `python-docx`.
  - TXT: `extract_txt_text()` reads UTF-8 text.
  - Empty files, unsupported extensions, unreadable files, and empty extracted text raise `TextExtractionError`.
- Chunking is implemented in `services/chunker.py`.
  - `chunk_pages()` splits page-aware extracted text.
  - `chunk_text()` normalizes whitespace and creates overlapping chunks using `CHUNK_SIZE = 800` and `CHUNK_OVERLAP = 120` from `config.py`.
- Chunk metadata includes:
  - `document_id`
  - `file_name`
  - `file_type`
  - `chunk_index`
  - `subject_id` when available
  - `page_number` for PDF pages when available
- SQLite persistence is initialized in `database.py`.
  - Stored tables include `student_profiles`, `subjects`, `documents`, `study_sessions`, `quiz_results`, and `weak_topics`.
  - The `documents` table stores file name, file type, local storage path, chunk count, processing status, retrieval readiness, and error message.
  - The `quiz_results` table stores learner answers, expected answers, scores, topics, and feedback.
  - The `weak_topics` table stores document/profile-scoped mistake counts.
- Other persistence layers:
  - ChromaDB stores chunk text, embeddings, metadata, and stable chunk IDs under `data/chroma/`.
  - Uploaded source files remain local under `data/uploads/`.
- Not stored by default:
  - The app does not send uploaded files, extracted text, learner answers, or embeddings to external APIs by default.
  - Full extracted text is not stored directly in SQLite; chunk text is stored in ChromaDB for retrieval.

## 2. RAG Pipeline

- Embedding generation is implemented in `services/embeddings.py`.
  - `embed_texts()` embeds document chunks using the local sentence-transformers model configured as `sentence-transformers/all-MiniLM-L6-v2`.
  - `embed_query()` embeds learner questions or requested topics before retrieval.
- Vector storage is implemented in `services/vector_store.py`.
  - `add_chunks()` upserts chunk documents, embeddings, metadata, and stable IDs into ChromaDB.
  - `search_chunks()` retrieves the top matching chunks using `TOP_K_CHUNKS = 4` by default.
  - Retrieval can optionally filter by `document_id`, which is used by Ask Mode, Explanation Mode, and Quiz Mode when an active document id is available.
- RAG orchestration is implemented in `services/rag.py`.
  - Ask Mode embeds the learner question, retrieves chunks, builds a grounded prompt, and calls the local LLM.
  - Ask Mode passes the current `document_id` when available, so vector retrieval is scoped to the active document.
  - Ask Mode checks whether retrieved chunks contain usable text before calling the LLM. If no usable context is found, it returns a learner-friendly insufficient-context response instead of generating from empty context.
  - Explanation Mode follows the same pattern but scopes retrieval to the current document.
- Retrieved context grounds the answer through prompt construction in `prompts.py`.
  - `build_grounded_qa_prompt()` and `build_explanation_prompt()` include source chunks in the prompt.
  - `GROUNDING_INSTRUCTION` tells the model to answer only from provided document context and to state when context is insufficient.
- Current limitations:
  - Retrieval quality depends on extracted text quality, chunking, and the local embedding model.
  - Ask Mode, Explanation Mode, and Quiz Mode can scope retrieval by `document_id` when a current document id is available.
  - If no `document_id` is available, Ask Mode falls back to unscoped retrieval to preserve existing behavior.
  - Ask Mode detects missing or empty retrieved text, but it does not use a semantic confidence threshold for weak-but-nonempty retrieval results.
  - There is no citation verifier that checks whether every generated sentence is directly supported.
  - ChromaDB distance scores are returned but not used for an explicit confidence threshold.

## 3. Prompting Strategy

- Prompt templates and builders live in `prompts.py`.
- Explanation prompting:
  - `build_explanation_prompt()` requires document context, profile style, optional response language, and a fixed explanation structure.
  - Secondary School explanations are capped at shorter length and use simple steps.
  - University CS explanations allow technical structure, assumptions, code/pseudocode when useful, and complexity/trade-off notes only when supported.
- Quiz generation prompting:
  - `build_quiz_prompt()` instructs the model to create questions only from provided context.
  - It requests structured fields: question text, type, expected answer, difficulty, skill tested, and source relevance.
  - `services/quiz.py` parses the model output through `parse_quiz_response()`.
- Correction prompting:
  - `build_correction_prompt()` asks the model to correct the learner answer using only document context.
  - It requests structured feedback: status, what went well, missing/confused content, expected answer, explanation, next step, diagnostic notes, and topic.
  - `parse_correction_response()` converts the raw LLM response into a stable dictionary.
- Hallucination reduction:
  - Prompts include `GROUNDING_INSTRUCTION`.
  - `INSUFFICIENT_CONTEXT_RESPONSE` defines a standard fallback when retrieved context is empty or insufficient.
  - The system passes retrieved chunks into answer, explanation, quiz, and correction prompts instead of asking the LLM to answer from memory.

## 4. Learner Profile Adaptation

- Supported profiles are initialized in `app.py`:
  - `Secondary School`: simple explanations, short steps, everyday examples.
  - `University CS`: technical explanations, code-aware examples, deeper reasoning.
- Profile behavior is centralized in `prompts.py` through `profile_style()`.
- Secondary School responses:
  - Use simple words and shorter explanations.
  - Prefer everyday examples and one clear next step.
  - Avoid unnecessary technical vocabulary.
- University CS responses:
  - Use precise technical terms.
  - Include comparisons, assumptions, code or pseudocode when useful.
  - Can discuss edge cases, complexity, and trade-offs when supported by the material.
- Educational value:
  - The same uploaded learning material can be explained at different levels.
  - This supports both a younger secondary learner who needs simple scaffolding and a university CS learner who needs technical reasoning.

## 5. Evaluation Cases

- A focused evaluation dataset is documented in `docs/evaluation_cases.md`. It defines expected behavior for retrieval, grounding, learner-profile adaptation, quiz generation, correction feedback, safety, robustness, and known deployment limitations.
- Demo and final-report validation steps are documented in `docs/demo_and_validation_plan.md`, including evidence screenshots to capture and a report evidence map.
- Ask Mode validation:
  - Backend coverage is listed in `TASKS.md` Phase 16 and implemented through `tests/test_rag.py`.
  - The app validates empty questions, retrieval readiness, grounded prompt construction, and Ollama error handling.
- Lesson Map UI validation:
  - Lesson Map is present in `app.py` through `render_lesson_map_mode()`.
  - `TASKS.md` Phase 17 records UI validation for Secondary School and University CS documents with real Ollama output.
  - `tests/test_lesson_map.py` covers profile prompts and empty chunk context.
- Explanation UI validation:
  - Explanation is present in `app.py` through `render_explanation_mode()`.
  - `TASKS.md` Phase 18 records UI validation for locked, empty-input, success, clear, and Ollama-error states.
  - `tests/test_rag.py` covers explanation prompt behavior, no-context handling, and document-scoped search.
- Quiz generation validation:
  - Quiz Mode is present in `app.py` through `render_quiz_mode()`.
  - `generate_grounded_quiz()` in `services/quiz.py` retrieves source chunks before generating a quiz.
  - `TASKS.md` Phase 19 records Secondary School and University CS UI validation with real Ollama output.
- Quiz parser validation with real Ollama output:
  - `TASKS.md` Phase 19 records Quiz Mode validation with real Ollama output.
  - Automated parser behavior is covered in `tests/test_quiz.py`.
- Answer correction feedback validation:
  - `correct_answer()` in `services/quiz.py` builds grounded correction prompts and parses structured feedback.
  - `TASKS.md` Phase 20 records tests for structured correction parsing, prompt grounding, empty answers, and persistence.
- Existing automated tests:
  - `tests/test_text_extractor.py`: supported extraction and invalid input behavior.
  - `tests/test_chunker.py`: chunk order and metadata.
  - `tests/test_database.py`, `tests/test_document_repository.py`, and `tests/test_quiz_repository.py`: SQLite schema and repository behavior.
  - `tests/test_embeddings.py` and `tests/test_vector_store.py`: embedding and vector store behavior, mostly with mocks.
  - `tests/test_llm.py`: Ollama request handling and error cases.
  - `tests/test_rag.py`: grounded prompt and retrieval orchestration.
  - `tests/test_quiz.py`: quiz generation, parsing, correction, weak-topic logic.
  - `tests/test_review.py` and `tests/test_app_review.py`: weak-topic review generation and UI helper payloads.

## 6. Failure Modes

| Failure mode | Risk | Likely cause | Current mitigation | Future improvement |
| --- | --- | --- | --- | --- |
| Bad PDF extraction | Missing or incorrect study context | Scanned PDF, unusual layout, or PyMuPDF text extraction limits | Empty readable pages raise `TextExtractionError`; selectable-text PDFs are supported | Add OCR only if project scope expands; show page-level extraction diagnostics |
| Empty or low-quality chunks | Retrieval gives weak evidence | Empty extraction, noisy text, chunk size mismatch | Empty text and empty chunks raise errors; Ask Mode returns an insufficient-context response when retrieved chunks have no usable text | Add chunk quality checks and preview more chunks |
| Irrelevant retrieval results | Answer may use weak context | Embedding mismatch, broad query, missing active document id, or low-quality chunks | Ask Mode, Explanation Mode, and Quiz Mode can filter retrieval by `document_id`; Ask Mode avoids LLM generation when no usable text is retrieved; top-k retrieval returns source chunks for review by user | Add confidence thresholds and stronger source support checks |
| LLM timeout | User cannot get explanation, quiz, or feedback | Local model is slow or request is too broad | `services/llm.py` has configurable `OLLAMA_TIMEOUT_SECONDS` and clear timeout message | Add shorter prompt fallback or progress/cancel controls |
| Hallucinated answers | Student may learn unsupported information | LLM ignores or stretches context | Grounding prompts and insufficient-context fallback | Add citation checking and stricter answer validation |
| Quiz parser failure | Quiz UI may show raw output or incomplete questions | Local model output does not match requested structure | Parser keeps `raw_response`; UI can display raw quiz output | Use JSON output prompting and schema validation |
| Correction feedback too vague | Student does not know how to improve | LLM produces generic feedback | Correction prompt requests diagnostics and next step | Add rubric-based scoring and minimum feedback requirements |
| User profile mismatch | Explanation level may be too easy or too technical | Wrong profile selected or unsupported profile name | `profile_style()` defaults to Secondary School for unknown values | Add clearer profile preview and per-response adjustment |
| Local model limitations | Lower quality or inconsistent output | Small local LLM, hardware limits, missing Ollama model | Ollama errors are handled; model is configurable through environment variables | Recommend tested local models and add model health checks |

## 7. Ethics and Safety

- The app should not pretend to be a perfect teacher.
  - It is a study assistant that generates explanations and feedback from uploaded material.
  - Students should verify important answers against source documents, class notes, or a teacher.
- Hallucination risk remains because local LLMs can produce unsupported or overconfident text.
  - The current design reduces this risk by grounding prompts in retrieved chunks and using an insufficient-context response when Ask Mode has no usable retrieved text.
- Over-reliance risk:
  - Students may accept generated feedback without thinking.
  - Safe use should encourage checking source chunks and using generated quizzes as practice, not as final authority.
- Age-appropriate explanations matter.
  - Secondary School responses should avoid unnecessary jargon and give short steps.
  - University CS responses can include technical reasoning when supported.
- Privacy:
  - Uploaded learning material, extracted text, embeddings, quiz answers, and correction feedback are kept local by default.
  - The MVP does not require paid APIs or cloud services.
- Safe educational boundaries:
  - The app is for learning support, revision, and practice.
  - It should not be used to replace a teacher, guarantee correctness, or answer outside the uploaded material.

## 8. Deployment Design

- Current deployment is a local MVP.
  - The app runs as a Streamlit application from `app.py`.
  - Required local directories are created by `create_required_directories()` in `config.py`.
  - SQLite stores structured app data in `data/study_buddy.db`.
  - ChromaDB stores vectors in `data/chroma/`.
  - Uploaded documents are saved in `data/uploads/`.
- Local AI components:
  - Embeddings use sentence-transformers locally.
  - Text generation uses Ollama through `services/llm.py`.
  - The default Ollama model is `qwen3:4b`, with `OLLAMA_MODEL`, `OLLAMA_HOST`, and `OLLAMA_TIMEOUT_SECONDS` environment overrides.
- Running locally:
  - Install dependencies from `requirements.txt`.
  - Ensure Ollama is running and the configured model is available.
  - Start the Streamlit app with `streamlit run app.py`.
- Possible future web deployment:
  - Not currently implemented.
  - A production deployment would need authentication, user-specific storage isolation, file cleanup policies, backups, monitoring, and stronger security controls.
  - If cloud LLMs were introduced, privacy rules and consent would need to change.
- Scalability considerations:
  - SQLite and local ChromaDB are suitable for a local MVP but not for many concurrent users.
  - Streamlit is useful for rapid local UI development but would need deployment hardening for production.
  - Production would likely require a managed database, background processing for large documents, vector database scaling, model serving capacity planning, and stricter evaluation.
