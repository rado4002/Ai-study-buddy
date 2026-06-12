"""ChromaDB vector storage for document chunks."""

from pathlib import Path
from typing import Any

from config import CHROMA_COLLECTION_NAME, CHROMA_DIR, TOP_K_CHUNKS


class VectorStoreError(RuntimeError):
    """Raised when ChromaDB operations fail."""


def get_client(chroma_path: Path = CHROMA_DIR):
    """Return a persistent ChromaDB client."""
    try:
        import chromadb
    except ImportError as exc:
        raise VectorStoreError("chromadb is not installed.") from exc

    try:
        chroma_path.mkdir(parents=True, exist_ok=True)
        return chromadb.PersistentClient(path=str(chroma_path))
    except Exception as exc:
        raise VectorStoreError(f"Failed to initialize ChromaDB at {chroma_path}.") from exc


def get_collection(
    chroma_path: Path = CHROMA_DIR,
    collection_name: str = CHROMA_COLLECTION_NAME,
):
    """Create or return the configured ChromaDB collection."""
    try:
        return get_client(chroma_path).get_or_create_collection(name=collection_name)
    except VectorStoreError:
        raise
    except Exception as exc:
        raise VectorStoreError(f"Failed to get ChromaDB collection '{collection_name}'.") from exc


def stable_chunk_id(chunk: dict[str, Any]) -> str:
    """Build a stable ChromaDB id from chunk metadata."""
    metadata = chunk.get("metadata", {})
    document_id = metadata.get("document_id", "no-document")
    file_name = metadata.get("file_name", "unknown")
    chunk_index = metadata.get("chunk_index")
    if chunk_index is None:
        raise VectorStoreError("Chunk metadata must include chunk_index.")
    return f"doc:{document_id}:file:{file_name}:chunk:{chunk_index}"


def _clean_metadata(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    return {key: value for key, value in metadata.items() if value is not None}


def add_chunks(
    chunks: list[dict[str, Any]],
    embeddings: list[list[float]],
    chroma_path: Path = CHROMA_DIR,
    collection_name: str = CHROMA_COLLECTION_NAME,
) -> None:
    """Store chunks, embeddings, metadata, and stable ids in ChromaDB."""
    if not chunks:
        raise VectorStoreError("Cannot store an empty chunk list.")
    if len(chunks) != len(embeddings):
        raise VectorStoreError("Chunk and embedding counts must match.")

    ids = [stable_chunk_id(chunk) for chunk in chunks]
    documents = [chunk.get("text", "") for chunk in chunks]
    if any(not document.strip() for document in documents):
        raise VectorStoreError("Cannot store chunks with empty text.")

    metadatas = [_clean_metadata(chunk.get("metadata", {})) for chunk in chunks]

    try:
        collection = get_collection(chroma_path, collection_name)
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
    except VectorStoreError:
        raise
    except Exception as exc:
        raise VectorStoreError("Failed to store chunks in ChromaDB.") from exc


def search_chunks(
    query_embedding: list[float],
    top_k: int = TOP_K_CHUNKS,
    chroma_path: Path = CHROMA_DIR,
    collection_name: str = CHROMA_COLLECTION_NAME,
    document_id: int | None = None,
) -> list[dict[str, Any]]:
    """Return top matching chunks with metadata and distance scores."""
    if not query_embedding:
        raise VectorStoreError("Query embedding cannot be empty.")
    if top_k <= 0:
        raise VectorStoreError("top_k must be greater than zero.")

    try:
        collection = get_collection(chroma_path, collection_name)
        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if document_id is not None:
            query_kwargs["where"] = {"document_id": document_id}
        results = collection.query(**query_kwargs)
    except VectorStoreError:
        raise
    except Exception as exc:
        raise VectorStoreError("Failed to search ChromaDB chunks.") from exc

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    return [
        {"text": text, "metadata": metadata or {}, "distance": distance}
        for text, metadata, distance in zip(documents, metadatas, distances)
    ]
