"""
SQLAlchemy ORM models for companies, articles, filings, market prices, and ingestion runs.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class CompanyModel(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    sector = Column(String(100), nullable=True)

    articles = relationship("ArticleModel", back_populates="company")
    filings = relationship("FilingModel", back_populates="company")
    market_prices = relationship("MarketPriceModel", back_populates="company")


class ArticleModel(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)
    title = Column(String(500), nullable=False)
    source = Column(String(100), nullable=False)
    url = Column(Text, nullable=True)
    published_at = Column(String(50), nullable=True)
    content_hash = Column(String(64), unique=True, index=True, nullable=False)
    content = Column(Text, nullable=True)

    company = relationship("CompanyModel", back_populates="articles")


class FilingModel(Base):
    __tablename__ = "filings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    filing_type = Column(String(20), nullable=False)  # 10-K, 10-Q, 8-K
    filing_date = Column(String(50), nullable=False)
    url = Column(Text, nullable=False)
    text = Column(Text, nullable=True)

    company = relationship("CompanyModel", back_populates="filings")


class MarketPriceModel(Base):
    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    ticker = Column(String(10), index=True, nullable=False)
    timestamp = Column(String(50), nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)

    company = relationship("CompanyModel", back_populates="market_prices")

    __table_args__ = (
        UniqueConstraint('ticker', 'timestamp', name='uq_ticker_timestamp'),
    )


class IngestionRunModel(Base):
    __tablename__ = "ingestion_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(50), nullable=False)
    status = Column(String(50), nullable=False)
    records_processed = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
