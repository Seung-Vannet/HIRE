"""Text extraction from PDF and DOCX files with optional OCR fallback."""

import io
from pathlib import Path
from typing import Optional, Tuple
import docx
import fitz  # PyMuPDF
from backend.app.core.config import settings
from backend.app.core.logging import logger


def extract_text_from_pdf(file_path: Path) -> str:
    """Extracts text layer from PDF using PyMuPDF."""
    text_parts = []
    try:
        doc = fitz.open(str(file_path))
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text("text")
            if page_text:
                text_parts.append(page_text)
        doc.close()
    except Exception as e:
        logger.warning(f"PyMuPDF failed on {file_path}: {e}. Trying pdfplumber fallback.")
        import pdfplumber
        with pdfplumber.open(str(file_path)) as pdf:
            for page in pdf.pages:
                pt = page.extract_text()
                if pt:
                    text_parts.append(pt)

    extracted = "\n".join(text_parts).strip()

    # OCR fallback if enabled and text is very short/empty
    if len(extracted) < 200 and settings.OCR_ENABLED:
        logger.info(f"Running OCR fallback for PDF: {file_path}")
        try:
            import pytesseract
            from PIL import Image

            ocr_parts = []
            doc = fitz.open(str(file_path))
            for page in doc:
                pix = page.get_pixmap()
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(img)
                if ocr_text:
                    ocr_parts.append(ocr_text)
            doc.close()
            if ocr_parts:
                extracted = "\n".join(ocr_parts).strip()
        except Exception as ocr_err:
            logger.error(f"OCR fallback failed: {ocr_err}")

    return extracted


def extract_text_from_docx(file_path: Path) -> str:
    """Extracts text from DOCX paragraphs and tables."""
    doc = docx.Document(str(file_path))
    parts = []

    # Paragraphs
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt:
            parts.append(txt)

    # Tables
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    return "\n".join(parts).strip()


def extract_text(file_path: Path) -> Tuple[str, Optional[str]]:
    """Extracts raw text from PDF or DOCX and checks length threshold.
    
    Returns:
        (extracted_text, review_reason_if_any)
    """
    ext = file_path.suffix.lower()
    text = ""
    review_reason = None

    try:
        if ext == ".pdf":
            text = extract_text_from_pdf(file_path)
        elif ext in [".docx", ".doc"]:
            text = extract_text_from_docx(file_path)
        else:
            return "", f"Unsupported file extension: {ext}"
    except Exception as exc:
        logger.error(f"Extraction error for {file_path}: {exc}")
        return "", f"Extraction failed: {str(exc)}"

    if not text or len(text.strip()) < 200:
        review_reason = (
            f"Extracted text is too short ({len(text)} chars < 200). "
            "File may be empty, image-based/scanned, or corrupted."
        )

    return text, review_reason
