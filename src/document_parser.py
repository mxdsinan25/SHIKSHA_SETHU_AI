"""Multi-format study-notes parser supporting PDF, Word (DOCX/DOC), Text, and PPTX."""

from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = ("pdf", "docx", "doc", "txt", "md", "pptx")
MAX_EXTRACTED_CHARS = 24000


class DocumentParseError(ValueError):
    """Raised when an uploaded study-notes file cannot be parsed."""


@dataclass(frozen=True)
class ParsedDocument:
    """Extracted text and metadata from an uploaded study-notes file."""

    filename: str
    file_type: str
    text: str
    unit_count: int
    unit_label: str
    char_count: int


def parse_uploaded_file(file_obj: BinaryIO, filename: str) -> ParsedDocument:
    """Extract clean study text from PDF, DOCX, DOC, TXT/MD, or PPTX files."""
    raw_bytes = file_obj.read()
    if not raw_bytes:
        raise DocumentParseError(f"'{filename}' is empty.")

    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        raise DocumentParseError(
            f"Unsupported format '.{ext}'. Please upload PDF, DOCX, DOC, TXT, MD, or PPTX."
        )

    if ext == "pdf":
        text, count = _parse_pdf(raw_bytes)
        unit_label = "pages"
    elif ext == "docx":
        text, count = _parse_docx(raw_bytes)
        unit_label = "sections"
    elif ext == "doc":
        text, count = _parse_doc(raw_bytes)
        unit_label = "sections"
    elif ext == "pptx":
        text, count = _parse_pptx(raw_bytes)
        unit_label = "slides"
    else:
        text, count = _parse_text(raw_bytes)
        unit_label = "lines"

    cleaned = _normalize_and_cap(text)
    if not cleaned:
        raise DocumentParseError(
            f"No readable text found in '{filename}'. If it is a scanned PDF, please use text-based notes."
        )

    return ParsedDocument(
        filename=filename,
        file_type=ext.upper(),
        text=cleaned,
        unit_count=count,
        unit_label=unit_label,
        char_count=len(cleaned),
    )


def _parse_pdf(raw_bytes: bytes) -> tuple[str, int]:
    """Extract text page by page from a PDF."""
    try:
        reader = PdfReader(BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentParseError(f"Unable to read PDF file: {exc}") from exc

    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        extracted = (page.extract_text() or "").strip()
        if extracted:
            pages.append(f"[Page {idx}]\n{extracted}")
    return "\n\n".join(pages), len(reader.pages)


def _parse_docx(raw_bytes: bytes) -> tuple[str, int]:
    """Extract paragraphs and tables from a Word .docx file."""
    try:
        doc = Document(BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentParseError(f"Unable to read DOCX file: {exc}") from exc

    parts: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    return "\n".join(parts), len(parts)


def _parse_doc(raw_bytes: bytes) -> tuple[str, int]:
    """Handle .doc files saved as OOXML, RTF, plain text, or legacy binary."""
    if raw_bytes.startswith(b"PK\x03\x04"):
        return _parse_docx(raw_bytes)

    if raw_bytes.lstrip().startswith(b"{\\rtf"):
        decoded = raw_bytes.decode("latin-1", errors="ignore")
        stripped = re.sub(r"\\[a-zA-Z]+-?\d*\s?|[{}\\]", " ", decoded)
        lines = [line.strip() for line in stripped.splitlines() if len(line.strip()) > 2]
        return "\n".join(lines), len(lines)

    # Legacy OLE2 binary .doc fallback: extract readable ASCII and UTF-16LE runs.
    if raw_bytes.startswith(b"\xD0\xCF\x11\xE0"):
        ascii_runs = re.findall(rb"[A-Za-z0-9 ,.;:()?!'\"/\-\n]{12,}", raw_bytes)
        decoded_chunks = [
            chunk.decode("latin-1", errors="ignore").strip()
            for chunk in ascii_runs
        ]
        filtered = [
            chunk
            for chunk in decoded_chunks
            if not chunk.startswith(("Root Entry", "WordDocument", "SummaryInformation"))
        ]
        if filtered:
            return "\n".join(filtered), len(filtered)
        raise DocumentParseError(
            "This legacy binary .doc file could not be decoded cleanly. "
            "Please save it as .docx or .pdf and upload again."
        )

    return _parse_text(raw_bytes)


def _parse_pptx(raw_bytes: bytes) -> tuple[str, int]:
    """Extract slide text, tables, and speaker notes from a PowerPoint .pptx file."""
    try:
        prs = Presentation(BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentParseError(f"Unable to read PPTX file: {exc}") from exc

    slides_output: list[str] = []
    for idx, slide in enumerate(prs.slides, start=1):
        slide_lines: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        slide_lines.append(text)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        slide_lines.append(" | ".join(cells))

        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                slide_lines.append(f"Speaker Notes: {notes}")

        if slide_lines:
            slides_output.append(f"[Slide {idx}]\n" + "\n".join(slide_lines))

    return "\n\n".join(slides_output), len(prs.slides)


def _parse_text(raw_bytes: bytes) -> tuple[str, int]:
    """Decode plain text or Markdown study notes."""
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            decoded = raw_bytes.decode(encoding)
            lines = [line.rstrip() for line in decoded.splitlines() if line.strip()]
            return "\n".join(lines), len(lines)
        except UnicodeDecodeError:
            continue
    decoded = raw_bytes.decode("utf-8", errors="ignore")
    lines = [line.rstrip() for line in decoded.splitlines() if line.strip()]
    return "\n".join(lines), len(lines)


def _normalize_and_cap(text: str, max_chars: int = MAX_EXTRACTED_CHARS) -> str:
    """Clean excessive whitespace and cap length for fast Gemini prompts."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    normalized = "\n".join(lines)
    if len(normalized) <= max_chars:
        return normalized
    return normalized[:max_chars] + "\n\n...[truncated for concise processing]"
