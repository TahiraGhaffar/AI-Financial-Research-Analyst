"""
Metadata normalization and attachment helper.
"""

from typing import Dict, Any, Optional


def create_document_metadata(
    ticker: str,
    company: str,
    source: str,
    document_type: str,
    document_id: str,
    url: str,
    published_at: str,
    section: Optional[str] = None
) -> Dict[str, Any]:
    """Creates a standardized metadata dictionary for processed documents and chunks."""
    return {
        "ticker": ticker.upper(),
        "company": company,
        "source": source,
        "document_type": document_type,
        "document_id": document_id,
        "url": url,
        "published_at": published_at,
        "section": section or "General"
    }
