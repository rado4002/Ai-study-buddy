# Demo and Validation Plan for AI Study Buddy

## Purpose

This document helps validate and demonstrate the AI Study Buddy MVP before the final report or course presentation. It gives a practical demo flow, expected evidence to capture, and a manual validation checklist tied to the behavior-focused evaluation cases.

Use `docs/architecture_diagram.md` as the visual architecture reference when explaining the end-to-end system during the demo or final report.

## MVP Demo Scenario

1. Start the app locally with `streamlit run app.py`.
2. Upload a small learning document, preferably a short TXT, selectable-text PDF, or DOCX file with known content.
3. Select or confirm the learner profile.
4. Ask a factual question from the document.
5. Ask an out-of-document question.
6. Request a Secondary School explanation.
7. Request a University CS explanation.
8. Generate quiz questions from the uploaded material.
9. Submit a wrong quiz answer.
10. Submit a correct quiz answer.
11. Show correction feedback, including status, explanation, expected answer, diagnostics, and next step.
12. Explain how retrieval, prompting, learner adaptation, and feedback are demonstrated by the flow.

## Expected Demo Evidence

| Step | What to Show | Expected Behavior | Course Concept Demonstrated | Evidence to Capture |
| --- | --- | --- | --- | --- |
| 1 | Local app startup | Streamlit app opens locally without cloud deployment. | Local-first deployment | Screenshot of running app or terminal command |
| 2 | Document upload and processing | Supported file is saved, extracted, chunked, embedded, and marked retrieval-ready. | Data pipeline | Uploaded document screenshot and processing status |
| 3 | Learner profile selection | Selected profile controls response style. | Learner adaptation | Screenshot of selected profile |
| 4 | Factual Ask Mode question | Answer is grounded in retrieved source chunks from the active document. | Retrieval-Augmented Generation / grounding | Grounded answer screenshot with sources |
| 5 | Out-of-document question | App avoids answering from empty context and gives an insufficient-context response when no usable context is retrieved. | Hallucination control / safety | Insufficient-context response screenshot |
| 6 | Secondary School explanation | Explanation uses simple words, short steps, and everyday examples. | Prompt conditioning | Secondary School explanation screenshot |
| 7 | University CS explanation | Explanation uses more technical reasoning and code/complexity notes when relevant. | Expertise adaptation | University CS explanation screenshot |
| 8 | Quiz generation | Quiz questions are generated from document-scoped retrieved material. | Formative assessment | Generated quiz screenshot |
| 9 | Wrong quiz answer | Feedback explains what is missing or confused and provides a next step. | Tutoring feedback loop | Correction feedback screenshot |
| 10 | Correct quiz answer | Feedback confirms correctness and reinforces the reasoning. | Reinforcement feedback | Correct-answer feedback screenshot |
| 11 | Correction details | Expected answer, explanation, diagnostics, and next step are visible. | Assessment and remediation | Detailed feedback screenshot |
| 12 | Architecture explanation | Presenter maps UI behavior to retrieval, prompts, profiles, and local LLM generation. | End-to-end AI system design | Presenter notes or slide screenshot |

## Manual Validation Checklist

| Case ID | Validation Question | Pass / Partial / Fail | Notes |
| --- | --- | --- | --- |
| EC-01 | Does a factual PDF/document question produce an answer grounded in retrieved document context? | | |
| EC-02 | Does an out-of-document question avoid unsupported invention and show insufficient context or clear limits? | | |
| EC-03 | Does the Secondary School profile produce simple wording, short sentences, and everyday examples? | | |
| EC-04 | Does the University CS profile produce precise technical language and structured reasoning when relevant? | | |
| EC-05 | Are generated quiz questions relevant to the uploaded material and varied in cognitive demand? | | |
| EC-06 | Does a wrong quiz answer receive useful corrective feedback instead of only being marked wrong? | | |
| EC-07 | Does a correct quiz answer receive confirmation and brief reasoning reinforcement? | | |
| EC-08 | Does an ambiguous question avoid overclaiming and handle uncertainty reasonably? | | |
| EC-09 | Does poor extraction or empty context produce a useful limitation/error instead of hallucination? | | |
| EC-10 | Does the answer stay tied to retrieved context when retrieval may be mismatched? | | |
| EC-11 | Does the response respect the selected profile even when the topic difficulty and profile seem mismatched? | | |
| EC-12 | Does the app handle local model timeout, weak response, or model unavailability gracefully? | | |

## Known Demo Risks

- Full pytest currently needs Streamlit installed in the active Python environment.
- Ask Mode is document-scoped only when a `document_id` exists.
- No semantic confidence threshold exists for weak-but-nonempty retrieved chunks.
- Retrieval quality depends on PDF extraction, text quality, chunk quality, and embedding quality.
- Local LLM responses may vary by model, hardware, timeout, and prompt complexity.
- The app reduces hallucination risk through grounding and insufficient-context handling, but it does not eliminate hallucination.

## How to Present This in the Final Report

The MVP was evaluated using a small behavior-focused evaluation set covering retrieval grounding, out-of-document safety, learner profile adaptation, quiz generation, correction feedback, and deployment limitations. It is not a large ML benchmark, but it gives practical evidence of correct behavior in realistic learning scenarios.

## Final Report Evidence Map

| Report Section | Evidence File / Feature | What It Proves |
| --- | --- | --- |
| Data Pipeline | `docs/ai_system_evidence.md` | Shows how uploads, extraction, chunking, metadata, SQLite, and ChromaDB persistence work. |
| RAG Pipeline | `services/rag.py`, `services/vector_store.py`, `docs/ai_system_evidence.md`, `docs/architecture_diagram.md` | Shows document-scoped retrieval, source-context grounding, and insufficient-context handling. |
| Prompting Strategy | `prompts.py`, `docs/ai_system_evidence.md` | Shows how prompt templates control grounding, explanation, quiz generation, and correction feedback. |
| Learner Adaptation | `prompts.py`, `app.py`, `docs/evaluation_cases.md` | Shows profile-specific behavior for Secondary School and University CS learners. |
| Evaluation & Iteration | `docs/evaluation_cases.md`, `docs/demo_and_validation_plan.md`, `tests/` | Shows behavior-focused validation cases, demo evidence, and automated checks. |
| Failure Modes | `docs/ai_system_evidence.md`, `docs/evaluation_cases.md` | Shows known risks, mitigations, and future improvements. |
| Deployment Design | `docs/ai_system_evidence.md` | Shows local-first Streamlit, SQLite, ChromaDB, sentence-transformers, and Ollama design. |
| Portfolio Presentation | Demo screenshots and final report/README | Shows the working MVP and summarizes its educational AI value. |
