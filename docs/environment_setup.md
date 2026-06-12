# Environment Setup

## Python

Use Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ollama

Install Ollama locally, start it, then pull a model.

```powershell
ollama pull qwen3:4b
```

Configured model name will live in `config.py`.

## Paths

- Uploads: `data/uploads/`
- ChromaDB: `data/chroma/`
- SQLite: `data/study_buddy.db`
- Docs: `docs/`
- Tests: `tests/`

## Environment Variables

None required for MVP.

Optional later:

- `OLLAMA_MODEL`
- `OLLAMA_HOST`

## Startup

```powershell
streamlit run app.py
```

`app.py` will be added during implementation.

## Troubleshooting

- Import errors: activate `.venv`, reinstall `requirements.txt`.
- LLM errors: confirm Ollama is running.
- Missing model: run `ollama pull <model-name>`.
- Write errors: check `data/uploads/` and `data/chroma/` permissions.
