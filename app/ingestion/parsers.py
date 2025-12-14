from pathlib import Path
from typing import Literal

from pypdf import PdfReader


def extract_text_from_pdf(path: str | Path) -> str:
    """
    Very simple PDF -> text extractor using pypdf.
    Concatenates text from all pages.
    """
    path = Path(path)
    reader = PdfReader(path)
    chunks = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        chunks.append(txt)
    return "\n\n".join(chunks)
