"""
Deterministic Python financial calculations module.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def calculate_percentage_change(new_price: float, old_price: float) -> float:
    """Computes percentage change between two prices."""
    if not old_price or old_price == 0.0:
        return 0.0
    return ((new_price - old_price) / old_price) * 100.0


def compute_market_summary(prices: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Computes deterministic summary metrics (high, low, return, average) from price history."""
    if not prices:
        return {"error": "No price records available"}

    closes = [p["close"] for p in prices if "close" in p]
    if not closes:
        return {"error": "No closing prices found"}

    start_price = closes[0]
    end_price = closes[-1]
    pct_change = calculate_percentage_change(end_price, start_price)

    return {
        "start_price": start_price,
        "end_price": end_price,
        "percentage_change": round(pct_change, 2),
        "period_high": max(closes),
        "period_low": min(closes),
        "average_close": round(sum(closes) / len(closes), 2)
    }
