import io
import pytest
from pypdf import PdfWriter
from app.services.pdf_service import extract_text_from_pdf, PDFExtractionError


def create_sample_pdf(text: str) -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    # pypdf PdfWriter can produce a valid PDF structure
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_extract_text_empty_file():
    with pytest.raises(PDFExtractionError) as exc_info:
        extract_text_from_pdf(b"")
    assert "empty" in str(exc_info.value).lower()


def test_extract_text_invalid_pdf_bytes():
    with pytest.raises(PDFExtractionError) as exc_info:
        extract_text_from_pdf(b"This is not a PDF file content")
    assert "could not read pdf file" in str(exc_info.value).lower() or "failed" in str(exc_info.value).lower()


def test_extract_text_image_only_or_empty_text():
    pdf_bytes = create_sample_pdf("blank page")
    with pytest.raises(PDFExtractionError) as exc_info:
        extract_text_from_pdf(pdf_bytes)
    assert "no readable text" in str(exc_info.value).lower()
