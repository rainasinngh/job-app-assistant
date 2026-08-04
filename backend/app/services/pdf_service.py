import io
import logging
from pypdf import PdfReader
from pypdf.errors import PyPdfError

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    pass


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract plain text from a PDF file byte stream."""
    if not pdf_bytes:
        raise PDFExtractionError("Uploaded file is empty.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise PDFExtractionError("PDF file is password protected or encrypted.") from exc

        extracted_pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                extracted_pages.append(text.strip())

        full_text = "\n\n".join(extracted_pages).strip()
        if not full_text:
            raise PDFExtractionError("No readable text could be extracted from the PDF. It may be scanned or image-only.")

        return full_text
    except PyPdfError as e:
        logger.error(f"Failed to parse PDF: {e}")
        raise PDFExtractionError(f"Could not read PDF file: {str(e)}") from e
    except PDFExtractionError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error extracting PDF text: {e}")
        raise PDFExtractionError(f"Failed to process PDF file: {str(e)}") from e
