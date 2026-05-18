from __future__ import annotations

import io
import re
from typing import BinaryIO


def extract_text_from_pdf(file_obj: BinaryIO) -> str:
    """Extract text from digital PDFs using pdfplumber."""
    import pdfplumber

    chunks: list[str] = []
    with pdfplumber.open(file_obj) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                chunks.append(text)
    return "\n".join(chunks).strip()


def extract_text_from_image(file_bytes: bytes) -> str:
    """Optional OCR for receipt/statement images (requires Tesseract)."""
    try:
        from PIL import Image
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "Image OCR requires Pillow and pytesseract. "
            "Install Tesseract OCR on your system, or upload CSV/PDF instead."
        ) from exc

    image = Image.open(io.BytesIO(file_bytes))
    return pytesseract.image_to_string(image).strip()


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
