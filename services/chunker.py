"""Document chunking with retrieval metadata."""

from typing import Any

from config import CHUNK_OVERLAP, CHUNK_SIZE


class ChunkingError(ValueError):
    """Raised when text cannot be chunked."""


def chunk_text(
    text: str,
    document_id: int | None,
    file_name: str,
    file_type: str,
    subject_id: int | None = None,
    page_number: int | None = None,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    start_index: int = 0,
) -> list[dict[str, Any]]:
    """Split text into overlapping chunks with metadata."""
    cleaned = " ".join(text.split())
    if not cleaned:
        raise ChunkingError("Cannot chunk empty text.")
    if chunk_size <= 0:
        raise ChunkingError("Chunk size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ChunkingError("Chunk overlap must be non-negative and smaller than chunk size.")

    chunks: list[dict[str, Any]] = []
    step = chunk_size - chunk_overlap
    for offset in range(0, len(cleaned), step):
        chunk = cleaned[offset : offset + chunk_size].strip()
        if not chunk:
            continue

        metadata: dict[str, Any] = {
            "document_id": document_id,
            "file_name": file_name,
            "file_type": file_type,
            "chunk_index": start_index + len(chunks),
        }
        if subject_id is not None:
            metadata["subject_id"] = subject_id
        if page_number is not None:
            metadata["page_number"] = page_number

        chunks.append({"text": chunk, "metadata": metadata})
        if offset + chunk_size >= len(cleaned):
            break

    return chunks


def chunk_pages(
    pages: list[dict[str, Any]],
    document_id: int | None,
    file_name: str,
    file_type: str,
    subject_id: int | None = None,
) -> list[dict[str, Any]]:
    """Chunk page-aware extracted text while preserving page numbers."""
    chunks: list[dict[str, Any]] = []
    for page in pages:
        page_chunks = chunk_text(
            text=page.get("text", ""),
            document_id=document_id,
            file_name=file_name,
            file_type=file_type,
            subject_id=subject_id,
            page_number=page.get("page_number"),
            start_index=len(chunks),
        )
        chunks.extend(page_chunks)
    if not chunks:
        raise ChunkingError("Cannot chunk empty pages.")
    return chunks
