"""
Document cleaning module using BeautifulSoup, trafilatura, and PyMuPDF.
"""

import logging
import re
from typing import Optional
from bs4 import BeautifulSoup
import trafilatura
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


def clean_html(html_content: str) -> str:
    """Cleans HTML content, removing boilerplate, scripts, and navigation using trafilatura and BeautifulSoup."""
    if not html_content:
        return ""
    
    # Try trafilatura first for main text extraction
    extracted = trafilatura.extract(html_content, include_comments=False, include_tables=True)
    if extracted:
        return normalize_whitespace(extracted)
    
    # Fallback to BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")
    for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
        element.decompose()
    
    text = soup.get_text(separator=" ")
    return normalize_whitespace(text)


def clean_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extracts and cleans text from PDF byte streams using PyMuPDF (fitz)."""
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = []
        for page in doc:
            full_text.append(page.get_text("text"))
        return normalize_whitespace("\n".join(full_text))
    except Exception as e:
        logger.error(f"Error extracting PDF text: {e}")
        return ""


def normalize_whitespace(text: str) -> str:
    """Normalizes whitespace and cleans up artifacts."""
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()
