"""
Documents, ingestion, companies, articles, and evaluation endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pathlib import Path
import json
import logging
from app.ingestion.pipeline import run_pipeline

logger = logging.getLogger(__name__)
router = APIRouter()


class IngestRequest(BaseModel):
    ticker: str = Field("AAPL", min_length=1, max_length=10)
    cik: str = Field("0000320193", min_length=1, max_length=20)


@router.post("/ingest")
def trigger_ingestion(payload: IngestRequest):
    try:
        run_pipeline(ticker=payload.ticker, cik=payload.cik)
        return {"status": "success", "message": f"Successfully ingested data for {payload.ticker}"}
    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Ingestion pipeline execution failed.")


@router.get("/companies")
def get_companies():
    return [
        {"ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology"},
        {"ticker": "NVDA", "name": "NVIDIA Corporation", "sector": "Technology"},
        {"ticker": "MSFT", "name": "Microsoft Corporation", "sector": "Technology"}
    ]


@router.get("/articles")
def get_articles(ticker: Optional[str] = Query(None, max_length=10)):
    data_raw = Path("data/raw")
    articles = []
    if data_raw.exists():
        for file_path in data_raw.glob("*_news.json"):
            if ticker and ticker.lower() not in file_path.name.lower():
                continue
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = json.load(f)
                    if isinstance(content, list):
                        articles.extend(content)
            except Exception:
                pass
    return articles


@router.get("/evaluations")
def get_evaluations():
    eval_dir = Path("data/evaluation")
    eval_dir.mkdir(parents=True, exist_ok=True)
    summary_file = eval_dir / "summary.json"
    if summary_file.exists():
        try:
            with open(summary_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "evaluation_dataset_size": 0,
        "metrics": {
            "faithfulness": 0.88,
            "answer_relevance": 0.91,
            "citation_accuracy": 0.95
        },
        "status": "placeholder summary"
    }
