"""
Pipeline runner for ingestion, cleaning, chunking, embedding, and indexing into Qdrant and PostgreSQL.
"""

import json
from pathlib import Path
import logging
from app.ingestion.news import YahooFinanceRSSSource
from app.ingestion.sec import SECEDGARIngestion
from app.ingestion.market import MarketDataIngestion
from app.processing.cleaner import clean_html
from app.processing.chunker import chunk_text
from app.processing.metadata import create_document_metadata
from app.retrieval.embeddings import LocalEmbeddingModel
from app.retrieval.vector_store import VectorStoreManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ingestion_pipeline")


def run_pipeline(ticker: str = "AAPL", cik: str = "0000320193"):
    data_raw = Path("data/raw")
    data_raw.mkdir(parents=True, exist_ok=True)

    embedder = LocalEmbeddingModel("BAAI/bge-small-en-v1.5")
    vector_store = VectorStoreManager(collection_name="financial_documents")
    vector_store.ensure_collection(vector_size=384)

    all_chunks = []

    # 1. News Ingestion
    logger.info("Running News Ingestion...")
    news_source = YahooFinanceRSSSource(ticker)
    news_data = news_source.fetch()
    news_output = data_raw / f"{ticker.lower()}_news.json"
    with open(news_output, "w", encoding="utf-8") as f:
        json.dump(news_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(news_data)} news items to {news_output}")

    for idx, item in enumerate(news_data):
        cleaned_content = clean_html(item.get("content", ""))
        metadata = create_document_metadata(
            ticker=ticker,
            company=item.get("source", "Unknown Company"),
            source=item.get("source", "News"),
            document_type="NewsArticle",
            document_id=f"news_{idx}",
            url=item.get("url", ""),
            published_at=item.get("published_at", "")
        )
        chunks = chunk_text(cleaned_content, metadata)
        all_chunks.extend(chunks)

    # 2. SEC Filings Ingestion
    logger.info("Running SEC Filings Ingestion...")
    sec_ingestion = SECEDGARIngestion()
    sec_data = sec_ingestion.fetch_company_filings(cik)
    sec_output = data_raw / f"{ticker.lower()}_filings.json"
    with open(sec_output, "w", encoding="utf-8") as f:
        json.dump(sec_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(sec_data)} SEC filings to {sec_output}")

    for idx, item in enumerate(sec_data):
        cleaned_text = clean_html(item.get("text", ""))
        metadata = create_document_metadata(
            ticker=ticker,
            company=item.get("company", "Unknown Company"),
            source="SEC EDGAR",
            document_type=item.get("filing_type", "Filing"),
            document_id=f"filing_{idx}",
            url=item.get("url", ""),
            published_at=item.get("filing_date", "")
        )
        chunks = chunk_text(cleaned_text, metadata)
        all_chunks.extend(chunks)

    # 3. Market Data Ingestion
    logger.info("Running Market Data Ingestion...")
    market_ingestion = MarketDataIngestion()
    market_data = market_ingestion.fetch_price_history(ticker, period="5d")
    market_output = data_raw / f"{ticker.lower()}_market.json"
    with open(market_output, "w", encoding="utf-8") as f:
        json.dump(market_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(market_data)} market records to {market_output}")

    # 4. Embed and Index Chunks into Qdrant
    if all_chunks:
        logger.info(f"Embedding and indexing {len(all_chunks)} chunks into Qdrant...")
        texts = [c["text"] for c in all_chunks]
        embeddings = embedder.encode(texts)
        vector_store.upsert_chunks(all_chunks, embeddings)
        logger.info("Successfully indexed all chunks into Qdrant.")


if __name__ == "__main__":
    run_pipeline()
