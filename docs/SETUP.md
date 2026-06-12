# Setup Guide

This project is designed to run locally with Python, Streamlit, SQLite, ChromaDB, sentence-transformers, and Ollama.

## Prerequisites

- Python 3.11+ recommended
- Ollama installed locally
- A local Ollama model available, defaulting to `qwen3:4b`
- Windows PowerShell for the commands below

Install the default model:

```powershell
ollama pull qwen3:4b
```

Make sure Ollama is running before using generation features.

## Environment Setup

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Dependencies are listed in `requirements.txt`:

- `streamlit`
- `chromadb`
- `sentence-transformers`
- `ollama`
- `pymupdf`
- `python-docx`
- `pytest`

## Configuration

The app reads these optional environment variables:

- `OLLAMA_HOST`: default `http://localhost:11434`
- `OLLAMA_MODEL`: default `qwen3:4b`
- `OLLAMA_TIMEOUT_SECONDS`: default `300`

Local data paths:

- uploads: `data/uploads/`
- vector store: `data/chroma/`
- SQLite database: `data/study_buddy.db`

## Running The App

Manual command:

```powershell
streamlit run app.py
```

Windows helper:

```powershell
.\run.bat
```

`run.bat` creates `.venv` if needed, activates it, installs dependencies, reminds you to pull the Ollama model, and starts Streamlit.

## Running Tests

GitHub documentation checks:

```powershell
python -m pytest tests/test_github_documentation.py
```

Answer Evaluation and integration checks:

```powershell
python -m pytest tests/test_answer_evaluation_end_to_end_integration.py
python -m pytest tests/test_answer_evaluation_quiz_adapter.py
python -m pytest tests/test_answer_evaluation_service.py
python -m pytest tests/test_answer_evaluation_contract.py
```

Quiz and persistence checks:

```powershell
python -m pytest tests/test_quiz.py
python -m pytest tests/test_quiz_repository.py --basetemp .pytest_tmp
```

Architecture documentation checks:

```powershell
python -m pytest tests/test_integrated_architecture_documentation.py
```

## Troubleshooting

### Streamlit command is not found

Activate the virtual environment and reinstall dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Ollama generation fails

Check that Ollama is running and the configured model is installed:

```powershell
ollama pull qwen3:4b
```

If you use a different model, set `OLLAMA_MODEL` before starting Streamlit.

### sentence-transformers model loading is slow or unavailable

The app uses local sentence-transformers embeddings. First model load can take time depending on the local environment. If model files are unavailable, embedding-dependent features may fail until dependencies and local model access are available.

### Pytest cache warning on Windows

Some environments show a `.pytest_cache` access warning. This does not necessarily mean tests failed; check the pytest pass/fail summary.
