"""Application configuration."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
CHROMA_DIR = DATA_DIR / "chroma"
SQLITE_PATH = DATA_DIR / "study_buddy.db"

SUPPORTED_FILE_EXTENSIONS = (".pdf", ".docx", ".txt")
SUPPORTED_FILE_TYPES = tuple(extension.removeprefix(".") for extension in SUPPORTED_FILE_EXTENSIONS)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
TOP_K_CHUNKS = 4

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_OLLAMA_MODEL_NAME = "qwen3:4b"
OLLAMA_MODEL_NAME = os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL_NAME).strip() or DEFAULT_OLLAMA_MODEL_NAME
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").strip() or "http://localhost:11434"
DEFAULT_OLLAMA_TIMEOUT_SECONDS = 300


def _int_from_env(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)).strip())
    except ValueError:
        return default
    return value if value > 0 else default


OLLAMA_TIMEOUT_SECONDS = _int_from_env(
    "OLLAMA_TIMEOUT_SECONDS",
    DEFAULT_OLLAMA_TIMEOUT_SECONDS,
)

CHROMA_COLLECTION_NAME = "study_buddy_chunks"


def create_required_directories() -> None:
    """Create local data directories required by the MVP."""
    for path in (DATA_DIR, UPLOADS_DIR, CHROMA_DIR):
        path.mkdir(parents=True, exist_ok=True)
