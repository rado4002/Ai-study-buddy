# AI Study Buddy

Local-first study assistant for learning from your own PDF, DOCX, and TXT documents.

AI Study Buddy is a Python and Streamlit MVP that turns uploaded study material into grounded learning support. It extracts text, chunks and embeds document content, stores it in a local ChromaDB vector store, retrieves relevant context, and uses a local Ollama model to generate study help such as explanations, Q&A, lesson maps, and quizzes.

The project also includes an Answer Evaluation subsystem for checking learner quiz answers. It is integrated through a small adapter boundary, keeps the existing LLM correction fallback, and preserves the original SQLite quiz persistence flow.

## Why I Built This

The goal was to build a practical AI learning tool that stays local by default. Instead of sending notes or learner answers to a cloud API, the MVP uses local storage, local embeddings, and a local LLM runtime through Ollama.

As a portfolio project, it demonstrates the full engineering path around an AI application: scoping, document processing, retrieval, local model integration, answer evaluation, persistence, validation, and architecture documentation.

## Features

### Document Learning

- Upload PDF, DOCX, or TXT files.
- Extract text locally.
- Split document text into chunks.
- Store document chunks and metadata in local ChromaDB.
- Organize learning around profiles, subjects, and uploaded documents.

### RAG-Based Study Support

- Retrieve document chunks for grounded answers.
- Ask questions against uploaded material.
- Generate grounded explanations.
- Generate lesson maps from processed document context.
- Respond with an insufficient-context message when the uploaded material does not support an answer.

### Quiz Generation

- Generate grounded quiz questions from retrieved document context.
- Preserve expected answers in the quiz payload.
- Display learner-facing questions in the Streamlit UI.

### Answer Evaluation

- Check learner answers through `services/answer_evaluation/quiz_adapter.py`.
- Convert quiz questions and learner answers into the Answer Evaluation input contract.
- Map evaluator labels back into the existing quiz correction payload.
- Keep the existing `services.quiz.correct_answer` LLM correction fallback if adapter-based evaluation fails.

### Persistence And Weak-Topic Review

- Store quiz results in local SQLite.
- Map quiz status to score with the existing contract:
  - `correct -> 1.0`
  - `partial -> 0.5`
  - `incorrect -> 0.0`
- Track weak topics from incorrect or partial quiz results.
- Generate review material from saved weak-topic history.

### Evaluation Evidence

- Includes a frozen reviewed answer-evaluation benchmark v3 as evidence only.
- Keeps benchmark v2 as a rollback baseline.
- Includes validation tests for adapter behavior, fallback behavior, persistence, weak-topic tracking, and architecture documentation.
- Benchmark datasets are not used as runtime logic.

## Tech Stack

- Python
- Streamlit
- SQLite
- ChromaDB
- sentence-transformers
- Ollama/local LLM
- PyMuPDF
- python-docx
- pytest

## How It Works

```text
Document upload
-> text extraction
-> chunking
-> embeddings
-> ChromaDB vector storage
-> retrieval
-> local LLM generation
-> quiz generation
-> answer evaluation
-> feedback
-> SQLite persistence and weak-topic tracking
```

At runtime, the app stays local-first: uploads are stored under `data/uploads/`, vectors under `data/chroma/`, and app data under `data/study_buddy.db`.

## High-Level Architecture

```text
app.py
  -> services/text_extractor.py
  -> services/chunker.py
  -> services/embeddings.py
  -> services/vector_store.py
  -> services/rag.py
  -> services/llm.py
  -> services/quiz.py
  -> services/answer_evaluation/quiz_adapter.py
  -> repositories/
  -> SQLite
```

For the full architecture, see [docs/ai_study_buddy_integrated_architecture.md](docs/ai_study_buddy_integrated_architecture.md).

## Setup

### Prerequisites

- Python 3.11+ recommended
- Ollama installed and running locally
- A local Ollama model, defaulting to `qwen3:4b`

Install the default local model:

```powershell
ollama pull qwen3:4b
```

### Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Optional environment variables:

- `OLLAMA_HOST`: default `http://localhost:11434`
- `OLLAMA_MODEL`: default `qwen3:4b`
- `OLLAMA_TIMEOUT_SECONDS`: default `300`

## Run Locally

```powershell
streamlit run app.py
```

On Windows, you can also run:

```powershell
.\run.bat
```

The batch file creates `.venv` if needed, installs dependencies, reminds you to install the Ollama model, and starts Streamlit.

## Demo Workflow

1. Start Ollama and run the Streamlit app.
2. Select a learner profile and subject.
3. Upload a PDF, DOCX, or TXT document.
4. Process the document.
5. Ask a grounded question or generate an explanation.
6. Generate a lesson map.
7. Generate a grounded quiz.
8. Answer a quiz question.
9. Review the Answer Evaluation feedback.
10. Check weak-topic review after incorrect or partial answers.

See [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for a more detailed walkthrough.

## Project Structure

```text
app.py                         Streamlit UI
config.py                      Local paths, model names, and app settings
database.py                    SQLite setup
models.py                      Shared data shapes
prompts.py                     Prompt templates
services/                      Business logic
services/answer_evaluation/    Answer Evaluation subsystem
repositories/                  SQLite access
data/uploads/                  Local uploaded files
data/chroma/                   Local ChromaDB storage
docs/                          Architecture, validation, and project docs
tests/                         pytest tests
training/answer_evaluation/    Benchmark and evaluation evidence
```

## Running Tests

Run focused documentation checks:

```powershell
python -m pytest tests/test_github_documentation.py
```

Run key integration and architecture checks:

```powershell
python -m pytest tests/test_answer_evaluation_end_to_end_integration.py
python -m pytest tests/test_answer_evaluation_quiz_adapter.py
python -m pytest tests/test_integrated_architecture_documentation.py
```

Run broader quiz persistence checks:

```powershell
python -m pytest tests/test_quiz.py
python -m pytest tests/test_quiz_repository.py --basetemp .pytest_tmp
```

## Documentation

- [Project overview](docs/PROJECT_OVERVIEW.md)
- [Setup guide](docs/SETUP.md)
- [Demo guide](docs/DEMO_GUIDE.md)
- [Documentation index](docs/DOCUMENTATION_INDEX.md)
- [Integrated architecture](docs/ai_study_buddy_integrated_architecture.md)
- [End-to-end validation](docs/answer_evaluation_end_to_end_validation.md)
- [Benchmark freeze](docs/answer_evaluation_benchmark_freeze.md)
- [Integration design hardening](docs/answer_evaluation_integration_design_hardening.md)

## Current Limitations

- Local-first prototype, not a production deployment.
- No authentication, cloud infrastructure, payments, or multi-user production setup.
- No browser-driven Streamlit E2E validation yet; current validation is function-level and unit/integration test based.
- No trained or fine-tuned classifier is implemented.
- Benchmark v3 is evaluation evidence only and is not used at runtime.
- No dedicated evaluator diagnostic database columns.
- `EvaluationResult.score` is not persisted in a dedicated database column.
- No context-aware answer evaluation using retrieved document context.
- No standalone flashcard feature.
- No LLM document summarization feature; the UI document summary is metadata/status display.
- Requires local dependencies such as Ollama, ChromaDB, and sentence-transformers availability.

## Roadmap

- Browser-driven Streamlit E2E validation.
- Optional subject threading into quiz answer evaluation.
- Context-aware answer evaluation using retrieved document context.
- Dedicated evaluator diagnostics persistence.
- Future trained or fine-tuned classifier experiment.
- Deployment packaging for easier local setup.
- UI refinements for answer-evaluation diagnostics.

## Portfolio Highlights

This project demonstrates:

- End-to-end AI application development.
- Local-first RAG pipeline design.
- Local LLM integration with Ollama.
- Document processing and vector retrieval.
- Grounded quiz generation.
- Adapter-based Answer Evaluation integration.
- Fallback-first safety design.
- SQLite persistence and weak-topic tracking.
- Benchmark discipline with frozen evidence artifacts.
- Focused testing, validation, and architecture documentation.
