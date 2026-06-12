"""Text extraction for supported local document files."""

from pathlib import Path
from typing import Any

from config import SUPPORTED_FILE_EXTENSIONS


class TextExtractionError(ValueError):
    """Raised when a file cannot be validated or extracted."""


def validate_supported_file(file_path: Path) -> None:
    """Validate extension and non-empty file size."""
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_FILE_EXTENSIONS:
        allowed = ", ".join(SUPPORTED_FILE_EXTENSIONS)
        raise TextExtractionError(f"Unsupported file type '{extension}'. Use: {allowed}.")
    if not path.exists() or not path.is_file():
        raise TextExtractionError(f"File not found: {path.name}")
    if path.stat().st_size == 0:
        raise TextExtractionError(f"File is empty: {path.name}")


def detect_file_type(file_path: Path) -> str:
    """Return the supported file type without a leading dot."""
    validate_supported_file(file_path)
    return Path(file_path).suffix.lower().removeprefix(".")


def clean_text(text: str) -> str:
    """Normalize extracted text for downstream chunking."""
    lines = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    cleaned = "\n".join(line for line in lines if line)
    return " ".join(cleaned.split())


def extract_text(file_path: Path) -> str:
    """Extract clean text from a supported file."""
    file_type = detect_file_type(file_path)
    if file_type == "pdf":
        text = "\n".join(page["text"] for page in extract_pdf_pages(file_path))
    elif file_type == "docx":
        text = extract_docx_text(file_path)
    elif file_type == "txt":
        text = extract_txt_text(file_path)
    else:
        raise TextExtractionError(f"Unsupported file type '{file_type}'.")

    text = clean_text(text)
    if not text:
        raise TextExtractionError(f"No readable text found in {Path(file_path).name}.")
    return text


def extract_text_with_pages(file_path: Path) -> list[dict[str, Any]]:
    """Extract text with page metadata when available."""
    file_type = detect_file_type(file_path)
    if file_type == "pdf":
        return extract_pdf_pages(file_path)

    text = extract_docx_text(file_path) if file_type == "docx" else extract_txt_text(file_path)
    text = clean_text(text)
    if not text:
        raise TextExtractionError(f"No readable text found in {Path(file_path).name}.")
    return [{"text": text, "page_number": None}]


def extract_pdf_pages(file_path: Path) -> list[dict[str, Any]]:
    """Extract PDF text by page using PyMuPDF."""
    validate_supported_file(file_path)
    try:
        import fitz

        pages: list[dict[str, Any]] = []
        with fitz.open(file_path) as document:
            for index, page in enumerate(document, start=1):
                text = clean_text(page.get_text("text"))
                if text:
                    pages.append({"text": text, "page_number": index})
    except Exception as exc:
        raise TextExtractionError(f"Failed to extract PDF text from {Path(file_path).name}.") from exc

    if not pages:
        raise TextExtractionError(f"No readable text found in {Path(file_path).name}.")
    return pages


def extract_pdf_text(file_path: Path) -> str:
    """Extract clean text from all readable PDF pages."""
    return clean_text("\n".join(page["text"] for page in extract_pdf_pages(file_path)))


def extract_docx_text(file_path: Path) -> str:
    """Extract clean paragraph text from a DOCX file."""
    validate_supported_file(file_path)
    try:
        from docx import Document

        document = Document(file_path)
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    except Exception as exc:
        raise TextExtractionError(f"Failed to extract DOCX text from {Path(file_path).name}.") from exc

    text = clean_text(text)
    if not text:
        raise TextExtractionError(f"No readable text found in {Path(file_path).name}.")
    return text


def extract_txt_text(file_path: Path) -> str:
    """Extract clean text from a UTF-8 TXT file."""
    validate_supported_file(file_path)
    try:
        text = Path(file_path).read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise TextExtractionError(f"TXT file must be UTF-8 encoded: {Path(file_path).name}.") from exc
    except OSError as exc:
        raise TextExtractionError(f"Failed to read TXT file: {Path(file_path).name}.") from exc

    text = clean_text(text)
    if not text:
        raise TextExtractionError(f"No readable text found in {Path(file_path).name}.")
    return text
