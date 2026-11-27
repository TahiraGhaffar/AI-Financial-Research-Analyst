import pytest
from app.processing.cleaner import clean_html, normalize_whitespace
from app.processing.metadata import create_document_metadata
from app.processing.chunker import chunk_text


def test_clean_html():
    html = "<html><body><script>var x = 1;</script><p>Hello World Financials</p></body></html>"
    cleaned = clean_html(html)
    assert "Hello World Financials" in cleaned
    assert "var x = 1" not in cleaned


def test_normalize_whitespace():
    text = "  Multiple    spaces   and \n newlines. "
    assert normalize_whitespace(text) == "Multiple spaces and newlines."


def test_create_document_metadata():
    meta = create_document_metadata(
        ticker="AAPL",
        company="Apple Inc.",
        source="SEC",
        document_type="10-K",
        document_id="doc_123",
        url="https://sec.gov/test",
        published_at="2023-10-01",
        section="Risk Factors"
    )
    assert meta["ticker"] == "AAPL"
    assert meta["section"] == "Risk Factors"


def test_chunk_text():
    text = "Word " * 1000
    meta = create_document_metadata(
        ticker="MSFT",
        company="Microsoft",
        source="News",
        document_type="Article",
        document_id="art_1",
        url="https://example.com",
        published_at="2023-10-01"
    )
    chunks = chunk_text(text, meta, target_chunk_size=200, overlap=20)
    assert len(chunks) > 1
    assert chunks[0]["ticker"] == "MSFT"
    assert "chunk_index" in chunks[0]
