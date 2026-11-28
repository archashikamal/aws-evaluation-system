"""Extract plain text from an uploaded PDF, DOCX or TXT file."""
import io
import os
import unicodedata

from docx import Document
from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class TextExtractionError(Exception):
    """Raised with a clear, user-facing message when a file can't be used."""


def _from_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise TextExtractionError("The PDF is password-protected.")
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _from_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:  # answers are sometimes written inside tables
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


NOT_TEXT_MESSAGE = "The file does not look like a text file."
# Control characters that are normal in text: tab, newline, carriage return, form feed
ALLOWED_CONTROL_CHARS = {chr(9), chr(10), chr(13), chr(12)}


def _has_control_chars(text: str) -> bool:
    """True if the text has control characters other than tab, newline, return or form feed."""
    return any(unicodedata.category(ch) == "Cc" and ch not in ALLOWED_CONTROL_CHARS for ch in text)


def _from_txt(data: bytes) -> str:
    """Decode a TXT file. Binary data (NUL bytes, odd control characters) is rejected."""
    if b"\x00" in data:  # NUL bytes never appear in real text files
        raise TextExtractionError(NOT_TEXT_MESSAGE)
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    # Fallback for old Windows files. cp1252 is latin-1 plus printable characters
    # (e.g. curly quotes) in 0x80-0x9F, so Word-style text still works. Bytes cp1252
    # cannot decode, or results with control characters, mean it is not text.
    try:
        text = data.decode("cp1252")
    except UnicodeDecodeError:
        raise TextExtractionError(NOT_TEXT_MESSAGE)
    if _has_control_chars(text):
        raise TextExtractionError(NOT_TEXT_MESSAGE)
    return text


def extract_text(filename: str, data: bytes) -> str:
    """Validate the file (type and size) and return its text."""
    extension = os.path.splitext(filename or "")[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise TextExtractionError("Unsupported file type. Upload a PDF, DOCX or TXT file.")
    if len(data) > MAX_FILE_BYTES:
        raise TextExtractionError("File is too large. The limit is 5 MB.")
    if not data:
        raise TextExtractionError("The file is empty.")

    try:
        if extension == ".pdf":
            text = _from_pdf(data)
        elif extension == ".docx":
            text = _from_docx(data)
        else:
            text = _from_txt(data)
    except TextExtractionError:
        raise
    except Exception as e:  # corrupt or unreadable file
        raise TextExtractionError(f"Could not read the {extension} file: it may be corrupt.") from e

    text = text.strip()
    if not text:
        raise TextExtractionError(
            "No text could be extracted from the file. If it is a scanned PDF or image, "
            "type the answer instead."
        )
    return text
