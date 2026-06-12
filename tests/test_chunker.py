import pytest

from services.chunker import ChunkingError, chunk_pages, chunk_text


def test_chunking_with_overlap():
    text = "abcdefghijklmnopqrstuvwxyz"

    chunks = chunk_text(
        text,
        document_id=1,
        file_name="letters.txt",
        file_type="txt",
        chunk_size=10,
        chunk_overlap=3,
    )

    assert [chunk["text"] for chunk in chunks] == [
        "abcdefghij",
        "hijklmnopq",
        "opqrstuvwx",
        "vwxyz",
    ]


def test_chunk_metadata_includes_required_fields():
    chunks = chunk_text(
        "one two three",
        document_id=12,
        file_name="notes.pdf",
        file_type="pdf",
        subject_id=3,
        page_number=2,
        chunk_size=100,
        chunk_overlap=10,
    )

    metadata = chunks[0]["metadata"]
    assert metadata == {
        "document_id": 12,
        "file_name": "notes.pdf",
        "file_type": "pdf",
        "chunk_index": 0,
        "subject_id": 3,
        "page_number": 2,
    }


def test_chunk_pages_preserves_page_numbers_and_global_indexes():
    pages = [
        {"text": "page one text", "page_number": 1},
        {"text": "page two text", "page_number": 2},
    ]

    chunks = chunk_pages(pages, document_id=1, file_name="notes.pdf", file_type="pdf")

    assert [chunk["metadata"]["chunk_index"] for chunk in chunks] == [0, 1]
    assert [chunk["metadata"]["page_number"] for chunk in chunks] == [1, 2]


def test_empty_text_rejected():
    with pytest.raises(ChunkingError, match="empty"):
        chunk_text("", document_id=None, file_name="empty.txt", file_type="txt")
