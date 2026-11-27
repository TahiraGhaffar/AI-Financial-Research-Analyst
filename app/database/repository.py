"""
Repository helpers for idempotent upserts and persistence of entities.
"""

import hashlib
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.database.models import CompanyModel, ArticleModel, FilingModel, MarketPriceModel, IngestionRunModel

logger = logging.getLogger(__name__)


class DatabaseRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_or_create_company(self, ticker: str, name: str, sector: Optional[str] = None) -> CompanyModel:
        company = self.session.query(CompanyModel).filter_by(ticker=ticker.upper()).first()
        if not company:
            company = CompanyModel(ticker=ticker.upper(), name=name, sector=sector)
            self.session.add(company)
            self.session.commit()
            self.session.refresh(company)
        return company

    def upsert_article(self, article_data: Dict[str, Any], company_id: Optional[int] = None) -> Optional[ArticleModel]:
        content = article_data.get("content", "")
        title = article_data.get("title", "")
        hash_input = f"{title}-{content}".encode("utf-8")
        content_hash = hashlib.sha256(hash_input).hexdigest()

        existing = self.session.query(ArticleModel).filter_by(content_hash=content_hash).first()
        if existing:
            return existing

        article = ArticleModel(
            company_id=company_id,
            title=title,
            source=article_data.get("source", "Unknown"),
            url=article_data.get("url", ""),
            published_at=article_data.get("published_at", ""),
            content_hash=content_hash,
            content=content
        )
        self.session.add(article)
        self.session.commit()
        self.session.refresh(article)
        return article

    def upsert_market_prices(self, prices: List[Dict[str, Any]], company_id: int):
        for p in prices:
            ticker = p["ticker"].upper()
            timestamp = p["timestamp"]
            existing = self.session.query(MarketPriceModel).filter_by(ticker=ticker, timestamp=timestamp).first()
            if not existing:
                mp = MarketPriceModel(
                    company_id=company_id,
                    ticker=ticker,
                    timestamp=timestamp,
                    open=p["open"],
                    high=p["high"],
                    low=p["low"],
                    close=p["close"],
                    volume=p["volume"]
                )
                self.session.add(mp)
        self.session.commit()
