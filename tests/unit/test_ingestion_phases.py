import pytest
from unittest.mock import MagicMock, patch
from app.ingestion.news import YahooFinanceRSSSource, GenericRSSSource
from app.ingestion.sec import SECEDGARIngestion
from app.ingestion.market import MarketDataIngestion
import pandas as pd
import datetime


@patch("feedparser.parse")
def test_yahoo_finance_rss_fetch(mock_parse):
    mock_entry = MagicMock()
    mock_entry.get.side_effect = lambda key, default=None: {
        "title": "Test AAPL Earnings",
        "published": "2023-10-01T00:00:00Z",
        "link": "https://example.com/aapl",
        "summary": "Apple announces good earnings."
    }.get(key, default)

    mock_feed = MagicMock()
    mock_feed.entries = [mock_entry]
    mock_parse.return_value = mock_feed

    source = YahooFinanceRSSSource("AAPL")
    articles = source.fetch()

    assert len(articles) == 1
    assert articles[0]["title"] == "Test AAPL Earnings"
    assert articles[0]["source"] == "Yahoo Finance"
    assert "url" in articles[0]


@patch("requests.get")
def test_sec_edgar_fetch(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "name": "Apple Inc.",
        "tickers": ["AAPL"],
        "filings": {
            "recent": {
                "form": ["10-K"],
                "filingDate": ["2023-10-28"],
                "accessionNumber": ["0000320193-23-000106"],
                "primaryDocument": ["aapl-2023.htm"]
            }
        }
    }
    mock_get.return_value = mock_response

    sec = SECEDGARIngestion(user_agent="TestAgent test@test.com")
    filings = sec.fetch_company_filings("0000320193", filing_types=["10-K"])

    assert len(filings) == 1
    assert filings[0]["ticker"] == "AAPL"
    assert filings[0]["filing_type"] == "10-K"
    assert "url" in filings[0]


@patch("yfinance.Ticker")
def test_market_data_fetch(mock_ticker_cls):
    mock_ticker = MagicMock()
    # Create sample dataframe with DatetimeIndex
    dates = pd.date_range(start="2023-10-01", periods=2)
    df = pd.DataFrame({
        "Open": [100.0, 102.0],
        "High": [105.0, 106.0],
        "Low": [99.0, 101.0],
        "Close": [104.0, 103.0],
        "Volume": [1000, 1200]
    }, index=dates)

    mock_ticker.history.return_value = df
    mock_ticker_cls.return_value = mock_ticker

    market = MarketDataIngestion()
    records = market.fetch_price_history("AAPL", period="5d")

    assert len(records) == 2
    assert records[0]["ticker"] == "AAPL"
    assert records[0]["close"] == 104.0
    assert records[1]["volume"] == 1200
