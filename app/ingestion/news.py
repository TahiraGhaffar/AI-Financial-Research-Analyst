"""
News ingestion modules supporting multiple generic RSS sources.
"""

import logging
from typing import List, Dict, Any
from datetime import datetime
import feedparser

logger = logging.getLogger(__name__)


class NewsSource:
    """Base interface for news sources."""
    def fetch(self) -> List[Dict[str, Any]]:
        raise NotImplementedError("Subclasses must implement fetch().")


class YahooFinanceRSSSource(NewsSource):
    """Yahoo Finance RSS news source implementation."""
    def __init__(self, ticker: str):
        self.ticker = ticker
        self.url = f"https://finance.yahoo.com/rss/headline?s={ticker}"

    def fetch(self) -> List[Dict[str, Any]]:
        logger.info(f"Fetching Yahoo Finance RSS for ticker: {self.ticker}")
        try:
            feed = feedparser.parse(self.url)
            articles = []
            for entry in feed.entries:
                published = entry.get("published", datetime.utcnow().isoformat())
                articles.append({
                    "title": entry.get("title", "No Title"),
                    "source": "Yahoo Finance",
                    "published_at": published,
                    "url": entry.get("link", ""),
                    "content": entry.get("summary", "")
                })
            return articles
        except Exception as e:
            logger.error(f"Error fetching Yahoo Finance RSS: {e}")
            return []


class GenericRSSSource(NewsSource):
    """Generic RSS feed ingestion source."""
    def __init__(self, feed_url: str, source_name: str = "Generic RSS"):
        self.feed_url = feed_url
        self.source_name = source_name

    def fetch(self) -> List[Dict[str, Any]]:
        logger.info(f"Fetching RSS feed from: {self.feed_url}")
        try:
            feed = feedparser.parse(self.feed_url)
            articles = []
            for entry in feed.entries:
                articles.append({
                    "title": entry.get("title", "No Title"),
                    "source": self.source_name,
                    "published_at": entry.get("published", datetime.utcnow().isoformat()),
                    "url": entry.get("link", ""),
                    "content": entry.get("summary", "")
                })
            return articles
        except Exception as e:
            logger.error(f"Error fetching generic RSS feed {self.feed_url}: {e}")
            return []
