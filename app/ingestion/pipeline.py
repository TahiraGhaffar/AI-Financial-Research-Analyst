"""
Pipeline runner for ingestion phases 2, 3, and 4.
"""

import json
from pathlib import Path
import logging
from app.ingestion.news import YahooFinanceRSSSource
from app.ingestion.sec import SECEDGARIngestion
from app.ingestion.market import MarketDataIngestion

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ingestion_pipeline")


def run_pipeline(ticker: str = "AAPL", cik: str = "0000320193"):
    data_raw = Path("data/raw")
    data_raw.mkdir(parents=True, exist_ok=True)

    # 1. News Ingestion
    logger.info("Running News Ingestion...")
    news_source = YahooFinanceRSSSource(ticker)
    news_data = news_source.fetch()
    news_output = data_raw / f"{ticker.lower()}_news.json"
    with open(news_output, "w", encoding="utf-8") as f:
        json.dump(news_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(news_data)} news items to {news_output}")

    # 2. SEC Filings Ingestion
    logger.info("Running SEC Filings Ingestion...")
    sec_ingestion = SECEDGARIngestion()
    sec_data = sec_ingestion.fetch_company_filings(cik)
    sec_output = data_raw / f"{ticker.lower()}_filings.json"
    with open(sec_output, "w", encoding="utf-8") as f:
        json.dump(sec_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(sec_data)} SEC filings to {sec_output}")

    # 3. Market Data Ingestion
    logger.info("Running Market Data Ingestion...")
    market_ingestion = MarketDataIngestion()
    market_data = market_ingestion.fetch_price_history(ticker, period="5d")
    market_output = data_raw / f"{ticker.lower()}_market.json"
    with open(market_output, "w", encoding="utf-8") as f:
        json.dump(market_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(market_data)} market records to {market_output}")


if __name__ == "__main__":
    run_pipeline()
