import pytest

from services.text_extractor import (
    TextExtractionError,
    detect_file_type,
    extract_docx_text,
    extract_text,
    extract_text_with_pages,
    extract_pdf_pages,
    extract_txt_text,
    validate_supported_file,
)


def test_supported_file_validation_accepts_txt(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("Algebra notes", encoding="utf-8")

    validate_supported_file(file_path)

    assert detect_file_type(file_path) == "txt"


def test_unsupported_file_rejected(tmp_path):
    file_path = tmp_path / "image.png"
    file_path.write_text("not supported", encoding="utf-8")

    with pytest.raises(TextExtractionError, match="Unsupported file type"):
        validate_supported_file(file_path)


def test_empty_file_rejected(tmp_path):
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(TextExtractionError, match="empty"):
        validate_supported_file(file_path)


def test_txt_extraction_returns_clean_text(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("  First line.\n\nSecond   line.  ", encoding="utf-8")

    assert extract_txt_text(file_path) == "First line. Second line."
    assert extract_text(file_path) == "First line. Second line."


def test_docx_extraction_returns_clean_text(tmp_path):
    docx = pytest.importorskip("docx")
    file_path = tmp_path / "notes.docx"
    document = docx.Document()
    document.add_paragraph("Variables store values.")
    document.add_paragraph("Functions group steps.")
    document.save(file_path)

    assert extract_docx_text(file_path) == "Variables store values. Functions group steps."


def test_pdf_extraction_returns_text_and_page_number(tmp_path):
    fitz = pytest.importorskip("fitz")
    file_path = tmp_path / "notes.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "PDF variables note")
    document.save(file_path)
    document.close()

    pages = extract_pdf_pages(file_path)

    assert pages == [{"text": "PDF variables note", "page_number": 1}]


def test_non_pdf_page_extraction_uses_no_page_number(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("Plain text notes", encoding="utf-8")

    pages = extract_text_with_pages(file_path)

    assert pages == [{"text": "Plain text notes", "page_number": None}]
