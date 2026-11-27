"""
Explicit tools for financial research agent (news, stock price, price history, filings, financial documents).
"""

import logging
from typing import List, Dict, Any, Optional
from app.ingestion.news import YahooFinanceRSSSource
from app.ingestion.market import MarketDataIngestion
from app.ingestion.sec import SECEDGARIngestion
from app.retrieval.search import SemanticSearcher

logger = logging.getLogger(__name__)


def search_news(query: str, ticker: Optional[str] = None) -> List[Dict[str, Any]]:
    """Searches news articles for a given query or ticker."""
    try:
        source = YahooFinanceRSSSource(ticker or query)
        return source.fetch()
    except Exception as e:
        logger.error(f"Error in search_news tool: {e}")
        return []


def get_stock_price(ticker: str, date: Optional[str] = None) -> Dict[str, Any]:
    """Retrieves current or historical quote info for a ticker."""
    try:
        market = MarketDataIngestion()
        history = market.fetch_price_history(ticker, period="5d")
        if history:
            return history[-1]
        return {"error": f"No price data found for {ticker}"}
    except Exception as e:
        logger.error(f"Error in get_stock_price tool: {e}")
        return {"error": str(e)}


def get_price_history(ticker: str, start: Optional[str] = None, end: Optional[str] = None, period: str = "1mo") -> List[Dict[str, Any]]:
    """Retrieves OHLCV price history for a ticker over a period or date range."""
    try:
        market = MarketDataIngestion()
        return market.fetch_price_history(ticker, period=period)
    except Exception as e:
        logger.error(f"Error in get_price_history tool: {e}")
        return []


def search_filings(ticker: str, filing_type: Optional[str] = None, cik: str = "0000320193") -> List[Dict[str, Any]]:
    """Searches public SEC EDGAR filings for a company."""
    try:
        sec = SECEDGARIngestion()
        types = [filing_type] if filing_type else ["10-K", "10-Q", "8-K"]
        return sec.fetch_company_filings(cik, filing_types=types)
    except Exception as e:
        logger.error(f"Error in search_filings tool: {e}")
        return []


def search_financial_documents(query: str, ticker: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
    """Performs semantic search across ingested financial documents and articles."""
    try:
        searcher = SemanticSearcher()
        return searcher.search(question=query, ticker=ticker, top_k=top_k)
    except Exception as e:
        logger.error(f"Error in search_financial_documents tool: {e}")
        return []
