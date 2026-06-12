from pathlib import Path
import importlib

import config


def test_paths_are_project_relative():
    assert config.DATA_DIR == config.PROJECT_ROOT / "data"
    assert config.UPLOADS_DIR == config.DATA_DIR / "uploads"
    assert config.CHROMA_DIR == config.DATA_DIR / "chroma"
    assert config.SQLITE_PATH == config.DATA_DIR / "study_buddy.db"
    assert all(isinstance(path, Path) for path in (config.DATA_DIR, config.UPLOADS_DIR))


def test_supported_file_extensions_and_models():
    assert config.SUPPORTED_FILE_EXTENSIONS == (".pdf", ".docx", ".txt")
    assert config.SUPPORTED_FILE_TYPES == ("pdf", "docx", "txt")
    assert config.CHUNK_SIZE > config.CHUNK_OVERLAP >= 0
    assert config.EMBEDDING_MODEL_NAME
    assert config.DEFAULT_OLLAMA_MODEL_NAME == "qwen3:4b"
    assert config.OLLAMA_MODEL_NAME == "qwen3:4b"
    assert config.OLLAMA_MODEL_NAME
    assert config.DEFAULT_OLLAMA_TIMEOUT_SECONDS == 120
    assert config.OLLAMA_TIMEOUT_SECONDS == 120
    assert config.CHROMA_COLLECTION_NAME


def test_ollama_model_can_be_overridden_by_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "custom-local-model")

    reloaded = importlib.reload(config)

    assert reloaded.OLLAMA_MODEL_NAME == "custom-local-model"
    monkeypatch.delenv("OLLAMA_MODEL")
    importlib.reload(config)


def test_blank_ollama_model_environment_uses_default(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "   ")

    reloaded = importlib.reload(config)

    assert reloaded.OLLAMA_MODEL_NAME == "qwen3:4b"
    monkeypatch.delenv("OLLAMA_MODEL")
    importlib.reload(config)


def test_ollama_timeout_can_be_overridden_by_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", "45")

    reloaded = importlib.reload(config)

    assert reloaded.OLLAMA_TIMEOUT_SECONDS == 45
    monkeypatch.delenv("OLLAMA_TIMEOUT_SECONDS")
    importlib.reload(config)


def test_invalid_ollama_timeout_environment_uses_default(monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", "not-a-number")

    reloaded = importlib.reload(config)

    assert reloaded.OLLAMA_TIMEOUT_SECONDS == 120
    monkeypatch.delenv("OLLAMA_TIMEOUT_SECONDS")
    importlib.reload(config)
