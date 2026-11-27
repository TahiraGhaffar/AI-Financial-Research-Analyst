"""
Query router module classifying questions into rag, market_data, sql, or rag_and_market.
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class QueryRouter:
    def route(self, question: str) -> str:
        q_lower = question.lower()
        
        has_price_keywords = any(kw in q_lower for kw in ["price", "stock price", "closing price", "shares", "quote", "volume", "market cap"])
        has_document_keywords = any(kw in q_lower for kw in ["why", "earnings", "report", "news", "filing", "risk", "guidance", "analysis", "revenue", "strategy"])

        if has_price_keywords and has_document_keywords:
            return "rag_and_market"
        elif has_price_keywords:
            return "market_data"
        else:
            return "rag"
