"""Local embedding generation with sentence-transformers."""

from functools import lru_cache

from config import EMBEDDING_MODEL_NAME


class EmbeddingError(RuntimeError):
    """Raised when local embedding generation fails."""


def _validate_text(text: str) -> str:
    cleaned = " ".join(text.split())
    if not cleaned:
        raise EmbeddingError("Cannot embed empty text.")
    return cleaned


@lru_cache(maxsize=1)
def load_embedding_model(model_name: str = EMBEDDING_MODEL_NAME):
    """Load and cache the configured local embedding model."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise EmbeddingError("sentence-transformers is not installed.") from exc

    try:
        return SentenceTransformer(model_name)
    except Exception as exc:
        raise EmbeddingError(f"Failed to load embedding model '{model_name}'.") from exc


def _to_float_list(vector) -> list[float]:
    if hasattr(vector, "tolist"):
        vector = vector.tolist()
    return [float(value) for value in vector]


def embed_text(text: str, model_name: str = EMBEDDING_MODEL_NAME) -> list[float]:
    """Generate an embedding for one text value."""
    return embed_texts([text], model_name=model_name)[0]


def embed_texts(texts: list[str], model_name: str = EMBEDDING_MODEL_NAME) -> list[list[float]]:
    """Generate embeddings for text chunks."""
    if not texts:
        raise EmbeddingError("Cannot embed an empty text list.")
    cleaned_texts = [_validate_text(text) for text in texts]

    try:
        model = load_embedding_model(model_name)
        embeddings = model.encode(cleaned_texts, convert_to_numpy=True)
    except EmbeddingError:
        raise
    except Exception as exc:
        raise EmbeddingError("Failed to generate embeddings.") from exc

    return [_to_float_list(vector) for vector in embeddings]


def embed_query(question: str, model_name: str = EMBEDDING_MODEL_NAME) -> list[float]:
    """Generate an embedding for a learner question."""
    return embed_text(question, model_name=model_name)
