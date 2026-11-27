#!/usr/bin/env python3
"""
Fetch company news for the AI Financial Research Analyst Project.
Phase 1: Ingestion foundation with Pydantic validation and fallback mechanisms.
"""

import argparse
from datetime import datetime
import json
import logging
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, HttpUrl, Field
import requests

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("fetch_company_news")


class NewsItem(BaseModel):
    title: str = Field(..., description="Title of the news article")
    source: str = Field(..., description="Publisher or source of the news")
    published_at: str = Field(..., description="Publication timestamp")
    url: str = Field(..., description="URL to the original article")
    content: str = Field(..., description="Snippet or full content of the news article")


def fetch_news_from_api(query: str, ticker: Optional[str] = None) -> List[NewsItem]:
    """
    Attempts to fetch news from a public API or fallback to mock data if unavailable.
    """
    api_key = os.getenv("NEWS_API_KEY")
    timeout = int(os.getenv("REQUEST_TIMEOUT", 10))
    
    term = ticker if ticker else query
    logger.info(f"Attempting to fetch news for query/ticker: {term}")

    # If no API key is provided, or as a robust fallback demonstration for Phase 1,
    # we use a sample fixture mode if the external call isn't fully configured.
    if not api_key:
        logger.warning("NEWS_API_KEY not found in environment. Activating fallback sample fixture mode.")
        return get_sample_fixtures(term)

    # Example endpoint integration (e.g., NewsAPI)
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": term,
        "apiKey": api_key,
        "language": "en",
        "pageSize": 5
    }

    try:
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        
        articles = data.get("articles", [])
        news_items = []
        for article in articles:
            news_items.append(
                NewsItem(
                    title=article.get("title", "No Title"),
                    source=article.get("source", {}).get("name", "Unknown Source"),
                    published_at=article.get("publishedAt", datetime.utcnow().isoformat()),
                    url=article.get("url", "https://example.com"),
                    content=article.get("description", "No content available.")
                )
            )
        return news_items
    except Exception as e:
        logger.error(f"API request failed: {e}. Falling back to sample fixtures.")
        return get_sample_fixtures(term)


def get_sample_fixtures(term: str) -> List[NewsItem]:
    """Returns sample mock news items for testing and resilient fallback."""
    return [
        v for v in [
            NewsItem(
                title=f"{term.upper()} Announces Strong Q3 Earnings Guidance",
                source="Financial Times",
                published_at=datetime.utcnow().isoformat(),
                url=f"https://example.com/news/{term}-q3-earnings",
                content=f"{term.upper()} reports higher-than-expected revenue growth driven by cloud and AI sectors."
            ),
            NewsItem(
                title=f"Market Analysts Upgrade {term.upper()} Stock Rating",
                source="Wall Street Journal",
                published_at=datetime.utcnow().isoformat(),
                url=f"https://example.com/news/{term}-upgrade",
                content=f"Leading investment banks have revised their price targets for {term.upper()} following recent product launches."
            )
        ]
    ]


def main():
    parser = argparse.ArgumentParser(description="Fetch company news for financial analysis.")
    parser.add_argument("--query", type=str, default="market", help="Search query string")
    parser.add_argument("--ticker", type=str, help="Company stock ticker symbol")
    parser.add_argument(
        "--output", 
        type=str, 
        default="data/raw/company_news.json", 
        help="Output JSON file path"
    )
    
    args = parser.parse_args()

    # Fetch news items
    news_items = fetch_news_from_api(query=args.query, ticker=args.ticker)

    # Ensure output directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Serialize to JSON matching schema requirements
    serialized_data = [item.model_dump() for item in news_items]
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(serialized_data, f, indent=2, ensure_ascii=False)

    logger.info(f"Successfully saved {len(news_items)} news items to {output_path}")


if __name__ == "__main__":
    main()
