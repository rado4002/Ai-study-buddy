import pytest

from services.vector_store import (
    VectorStoreError,
    add_chunks,
    get_collection,
    search_chunks,
    stable_chunk_id,
)


pytest.importorskip("chromadb")


def _chunks():
    return [
        {
            "text": "algebra variables equations",
            "metadata": {
                "document_id": 1,
                "file_name": "math.txt",
                "file_type": "txt",
                "chunk_index": 0,
                "subject_id": 2,
            },
        },
        {
            "text": "biology cells organisms",
            "metadata": {
                "document_id": 1,
                "file_name": "math.txt",
                "file_type": "txt",
                "chunk_index": 1,
                "subject_id": 2,
            },
        },
    ]


def test_collection_creation(tmp_path):
    collection = get_collection(tmp_path / "chroma", "test_collection")

    assert collection.name == "test_collection"


def test_stable_chunk_id_uses_metadata():
    assert stable_chunk_id(_chunks()[0]) == "doc:1:file:math.txt:chunk:0"


def test_storing_and_retrieving_relevant_chunks(tmp_path):
    chroma_path = tmp_path / "chroma"
    collection_name = "retrieval_test"

    add_chunks(
        chunks=_chunks(),
        embeddings=[[1.0, 0.0], [0.0, 1.0]],
        chroma_path=chroma_path,
        collection_name=collection_name,
    )

    results = search_chunks(
        query_embedding=[1.0, 0.0],
        top_k=1,
        chroma_path=chroma_path,
        collection_name=collection_name,
    )

    assert len(results) == 1
    assert results[0]["text"] == "algebra variables equations"
    assert results[0]["metadata"]["chunk_index"] == 0
    assert "distance" in results[0]


def test_search_can_filter_by_document_id(tmp_path):
    chroma_path = tmp_path / "chroma"
    collection_name = "document_filter_test"
    chunks = _chunks() + [
        {
            "text": "algebra from another document",
            "metadata": {
                "document_id": 2,
                "file_name": "other.txt",
                "file_type": "txt",
                "chunk_index": 0,
                "subject_id": 2,
            },
        }
    ]

    add_chunks(
        chunks=chunks,
        embeddings=[[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]],
        chroma_path=chroma_path,
        collection_name=collection_name,
    )

    results = search_chunks(
        query_embedding=[1.0, 0.0],
        top_k=2,
        chroma_path=chroma_path,
        collection_name=collection_name,
        document_id=2,
    )

    assert len(results) == 1
    assert results[0]["metadata"]["document_id"] == 2
    assert results[0]["text"] == "algebra from another document"


def test_store_rejects_embedding_count_mismatch(tmp_path):
    with pytest.raises(VectorStoreError, match="counts must match"):
        add_chunks(_chunks(), [[1.0, 0.0]], chroma_path=tmp_path / "chroma")
