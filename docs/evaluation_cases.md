# Evaluation Cases for AI Study Buddy

## Purpose

This document defines a small evaluation set for checking whether AI Study Buddy behaves correctly across:

- retrieval
- grounding
- prompt conditioning
- learner profile adaptation
- quiz generation
- correction feedback
- safety
- robustness
- deployment limitations

The goal is to make MVP testing more systematic than manually trying features without expected outcomes.

For final presentation preparation, `docs/demo_and_validation_plan.md` turns these evaluation cases into a concrete demo flow, screenshot checklist, and final report evidence map.

## Evaluation Table

| Case ID | Case Type | Input / User Action | Expected Behavior | AI Concept | Current Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| EC-01 | Factual PDF Question | Ask a question answerable from uploaded learning material. | The answer should be grounded in retrieved document context. | Retrieval-Augmented Generation / grounding. | Supported. | Ask Mode now passes the active `document_id` when available. Still verify source chunks when multiple documents exist. |
| EC-02 | Out-of-Document Question | Ask a question unrelated to the uploaded material. | The app should avoid inventing an answer and should say the context is insufficient, or answer with clear limits. | Safety / hallucination control. | Partially supported; needs verification. | Ask Mode returns an insufficient-context response when retrieval returns no usable text. Weak-but-nonempty irrelevant retrieval still needs manual testing. |
| EC-03 | Secondary School Explanation | Ask for an explanation using the Secondary School learner profile. | Simple words, short sentences, everyday examples, minimal technical vocabulary. | Prompt conditioning / learner adaptation. | Supported. | `prompts.py` includes specific Secondary School style and explanation structure. |
| EC-04 | University CS Explanation | Ask for an explanation using the University CS learner profile. | More precise explanation, technical vocabulary, structured reasoning, and code or complexity notes when relevant. | Prompt conditioning / expertise adaptation. | Supported. | `prompts.py` includes University CS style guidance and a technical explanation structure. |
| EC-05 | Quiz Generation from Material | Generate quiz questions from uploaded learning material. | Questions should be relevant to the material and should move from simple recall toward deeper understanding when possible. | Content generation / formative assessment. | Supported. | Quiz Mode retrieves document-scoped chunks before generation. Parser stability should still be checked with local model output. |
| EC-06 | Wrong Quiz Answer | Submit an incorrect answer to a generated quiz question. | The system should explain why the answer is wrong, provide the correct reasoning, and guide the learner without only saying "wrong." | Feedback loop / tutoring behavior. | Supported. | Correction prompts request missing/confused content, expected answer, explanation, diagnostics, and next step. |
| EC-07 | Correct Quiz Answer | Submit a correct answer. | The system should confirm correctness and briefly reinforce the reasoning. | Feedback loop / reinforcement. | Supported. | Status parsing supports `correct`, `partial`, and `incorrect`. Reinforcement quality depends on local LLM output. |
| EC-08 | Ambiguous Question | Ask a vague question such as "Explain this" without enough context. | The app should clarify, answer with limits, or use the most relevant available context carefully. | Robustness / uncertainty handling. | Needs verification. | The current app does not implement an explicit clarification loop. |
| EC-09 | Poor PDF Extraction or Empty Context | Upload or process a document with weak extracted text, or ask when no useful chunks exist. | The app should not hallucinate. It should surface a useful limitation or error message. | Data pipeline reliability / failure handling. | Partially supported; needs verification. | Extraction and chunking raise errors for empty text; Ask Mode returns insufficient context when retrieval has no usable text; poor but non-empty text still needs manual evaluation. |
| EC-10 | Retrieval Mismatch | Ask a question where retrieved chunks may be irrelevant. | The answer should avoid overclaiming and should stay tied to retrieved context. | Retrieval quality / grounding limitation. | Partially supported; needs verification. | Ask Mode supports active-document filtering, but retrieval mismatch can still happen from broad queries, weak chunks, or missing `document_id` fallback. |
| EC-11 | Learner Profile Mismatch | Ask a technical question using Secondary School profile, or ask a simple concept using University CS profile. | The response should respect the selected learner profile while still remaining accurate. | Personalization / profile-controlled generation. | Needs verification. | Prompt conditioning exists, but actual response quality should be compared across profiles. |
| EC-12 | Local Model Timeout or Weak Response | Ask a large or complex explanation question using the local LLM. | The app should handle failure gracefully and avoid showing stale or misleading output. | Deployment limitation / reliability. | Partially supported; needs verification. | `services/llm.py` handles timeout errors, and Explanation Mode clears stale output before new requests according to `TASKS.md`. Runtime behavior depends on model and hardware. |

## Manual Evaluation Workflow

1. Upload a small known learning document.
2. Select a learner profile.
3. Run each evaluation case.
4. Compare the observed behavior with the expected behavior.
5. Mark the result as Pass, Partial, Fail, or Needs Verification.
6. Record screenshots or short notes as evidence.
7. Use failed cases to guide future iteration.

## Suggested Result Tracking Table

| Date | Case ID | Result | Evidence / Screenshot | Issue Found | Follow-up Action |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## Connection to Course Concepts

- Retrieval-Augmented Generation: EC-01, EC-05, EC-10.
- Prompt engineering: EC-03, EC-04, EC-06, EC-07.
- Learner adaptation: EC-03, EC-04, EC-11.
- Formative assessment: EC-05.
- Feedback loop: EC-06, EC-07.
- Hallucination control: EC-02, EC-09, EC-10.
- Robustness: EC-08, EC-09, EC-12.
- Failure mode analysis: EC-09, EC-10, EC-12.
- Deployment constraints: EC-12.
- Evaluation and iteration: all cases, especially cases marked Needs verification.

## Known Evaluation Limitations

- This is a small evaluation set, not a large ML benchmark.
- It is designed for MVP behavior validation.
- Some cases require manual testing.
- Full pytest collection currently depends on Streamlit being installed.
- Ask Mode retrieval is document-scoped when an active `document_id` is available, but fallback behavior without a `document_id` remains unscoped.
- Ask Mode has a no-usable-context guard, but there is no reliable confidence threshold for weak-but-nonempty retrieved chunks.
- The active folder was not recognized as a Git repository during the previous Codex run, so git status could not be used as evidence.
