"""File type / size limits and text extraction."""
import io

import pytest
from docx import Document
from pypdf import PdfWriter

from app.services import text_extractor as te


def make_docx(text):
    doc = Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_text_pdf(text):
    """Hand-build a tiny one-page PDF containing `text` (pypdf repairs the xref table)."""
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode()
    return (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
        b"4 0 obj<</Length " + str(len(stream)).encode() + b">>stream\n" + stream + b"\nendstream endobj\n"
        b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
        b"trailer<</Root 1 0 R/Size 6>>\nstartxref\n0\n%%EOF"
    )


def test_txt_utf8():
    assert te.extract_text("a.txt", "héllo world".encode()) == "héllo world"


def test_txt_non_utf8_falls_back():
    assert "caf" in te.extract_text("a.txt", "café".encode("cp1252"))


def test_docx():
    assert te.extract_text("a.docx", make_docx("Photosynthesis text")) == "Photosynthesis text"


def test_pdf_with_text():
    assert "Hello PDF" in te.extract_text("a.pdf", make_text_pdf("Hello PDF"))


def test_extension_is_case_insensitive():
    assert te.extract_text("A.TXT", b"hello there") == "hello there"


@pytest.mark.parametrize("name", ["a.exe", "a.png", "a.doc", "noextension", ""])
def test_unsupported_types_rejected(name):
    with pytest.raises(te.TextExtractionError, match="Unsupported file type"):
        te.extract_text(name, b"data")


def test_size_limit():
    te.extract_text("a.txt", b"x" * te.MAX_FILE_BYTES)  # exactly 5 MB is allowed
    with pytest.raises(te.TextExtractionError, match="too large"):
        te.extract_text("a.txt", b"x" * (te.MAX_FILE_BYTES + 1))


def test_empty_file():
    with pytest.raises(te.TextExtractionError, match="empty"):
        te.extract_text("a.txt", b"")


def test_whitespace_only_txt_has_no_text():
    with pytest.raises(te.TextExtractionError, match="No text"):
        te.extract_text("a.txt", b"  \n\t ")


def test_blank_pdf_has_no_text():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(te.TextExtractionError, match="No text"):
        te.extract_text("scan.pdf", buf.getvalue())


def test_corrupt_files_give_clear_error():
    with pytest.raises(te.TextExtractionError, match="corrupt"):
        te.extract_text("a.pdf", b"not a pdf at all")
    with pytest.raises(te.TextExtractionError, match="corrupt"):
        te.extract_text("a.docx", b"not a docx")


# --- real-content checks (file type is not trusted from the extension alone) ---

def test_txt_with_nul_bytes_rejected():
    with pytest.raises(te.TextExtractionError, match="does not look like a text file"):
        te.extract_text("a.txt", b"MZ\x90\x00\x00" * 10)
    with pytest.raises(te.TextExtractionError, match="does not look like a text file"):
        te.extract_text("a.txt", b"valid start\x00valid end")  # a single NUL is enough


def test_txt_invalid_utf8_with_control_chars_rejected():
    with pytest.raises(te.TextExtractionError, match="does not look like a text file"):
        te.extract_text("a.txt", b"\xff\xfe\x01\x02 binary")


def test_txt_undecodable_fallback_bytes_rejected():
    # 0x81 is not defined in cp1252, so this is not Windows text either
    with pytest.raises(te.TextExtractionError, match="does not look like a text file"):
        te.extract_text("a.txt", b"abc \x81 def")


def test_txt_latin1_fallback_without_control_chars_allowed():
    assert te.extract_text("a.txt", "café ‘quoted’".encode("cp1252")) == "café ‘quoted’"


def test_txt_allows_tabs_and_newlines():
    assert te.extract_text("a.txt", b"line one\r\n\tline two\n") == "line one\r\n\tline two"


def test_pdf_extension_with_text_content_rejected():
    with pytest.raises(te.TextExtractionError, match="corrupt"):
        te.extract_text("fake.pdf", b"This is plain text, not a PDF.")


def test_docx_extension_with_text_content_rejected():
    with pytest.raises(te.TextExtractionError, match="corrupt"):
        te.extract_text("fake.docx", b"This is plain text, not a DOCX.")


def test_docx_extension_with_non_docx_zip_rejected():
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("hello.txt", "just a zip")
    with pytest.raises(te.TextExtractionError, match="corrupt"):
        te.extract_text("fake.docx", buf.getvalue())


def test_exe_content_named_pdf_or_docx_rejected():
    for name in ("a.pdf", "a.docx"):
        with pytest.raises(te.TextExtractionError, match="corrupt"):
            te.extract_text(name, b"MZ\x90\x00\x03\x00\x00\x00 fake exe")
