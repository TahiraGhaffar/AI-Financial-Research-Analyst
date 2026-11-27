"""
Market data ingestion using yfinance.

Important Architectural Note:
Structured market data belongs in SQL/PostgreSQL rather than the vector database.
"""

import logging
import yfinance as yf
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class MarketDataIngestion:
    """Fetches stock OHLCV market history and quotes."""
    def fetch_price_history(self, ticker: str, period: str = "1mo") -> List[Dict[str, Any]]:
        logger.info(f"Fetching market price history for {ticker} over period {period}")
        try:
            t = yf.Ticker(ticker)
            df = t.history(period=period)
            records = []
            for idx, row in df.iterrows():
                records.append({
                    "ticker": ticker.upper(),
                    "timestamp": idx.isoformat(),
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"])
                })
            return records
        except Exception as e:
            logger.error(f"Failed to fetch market data for {ticker}: {e}")
            return []
