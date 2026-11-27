"""
Cross-encoder reranker module using BAAI/bge-reranker-base.
"""

import logging
import os
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class Reranker:
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-base")
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
                logger.info(f"Loading cross-encoder reranker model: {self.model_name}")
                self._model = CrossEncoder(self.model_name)
            except Exception as e:
                logger.error(f"Failed to load reranker model {self.model_name}: {e}")
                self._model = "fallback"

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
        if not candidates:
            return []

        self._load_model()

        if self._model == "fallback" or self._model is None:
            logger.warning("Using fallback sorting for candidates due to missing/unloaded reranker model.")
            # Sort by vector similarity score descending
            sorted_candidates = sorted(candidates, key=lambda x: x.get("score", 0.0), reverse=True)
            return sorted_candidates[:top_n]

        pairs = [[query, c.get("text", "")] for c in candidates]
        try:
            scores = self._model.predict(pairs)
            for i, score in enumerate(scores):
                candidates[i]["rerank_score"] = float(score)

            # Sort by rerank score descending
            sorted_candidates = sorted(candidates, key=lambda x: x.get("rerank_score", 0.0), reverse=True)
            return sorted_candidates[:top_n]
        except Exception as e:
            logger.error(f"Reranking prediction failed: {e}. Falling back to original order.")
            return candidates[:top_n]
