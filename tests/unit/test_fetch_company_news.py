import json
from pathlib import Path
from fetch_company_news import NewsItem, get_sample_fixtures


def test_news_item_schema_validation():
    """Verify that NewsItem Pydantic model correctly validates and serializes data."""
    data = {
        "title": "Test Title",
        "source": "Test Source",
        "published_at": "2023-10-01T00:00:00Z",
        "url": "https://example.com",
        "content": "Test content snippet."
    }
    item = NewsItem(**data)
    assert item.title == "Test Title"
    assert item.source == "Test Source"
    
    dumped = item.model_dump()
    assert dumped["title"] == "Test Title"


def test_get_sample_fixtures():
    """Verify sample fixtures return valid NewsItem instances."""
    fixtures = get_sample_fixtures("AAPL")
    assert len(fixtures) > 0
    for item in fixtures:
        assert isinstance(item, NewsItem)
        assert "AAPL" in item.title or "AAPL" in item.content
