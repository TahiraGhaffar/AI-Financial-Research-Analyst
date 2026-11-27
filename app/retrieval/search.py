"""
Semantic retrieval module integrating embeddings and Qdrant search with metadata filters.
"""

import logging
from typing import List, Dict, Any, Optional
from app.retrieval.embeddings import LocalEmbeddingModel
from app.retrieval.vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class SemanticSearcher:
    def __init__(self, embedding_model: Optional[LocalEmbeddingModel] = None, vector_store: Optional[VectorStoreManager] = None):
        self.embedding_model = embedding_model or LocalEmbeddingModel()
        self.vector_store = vector_store or VectorStoreManager()

    def search(
        self,
        question: str,
        top_k: int = 10,
        ticker: Optional[str] = None,
        document_type: Optional[str] = None,
        source: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        logger.info(f"Executing semantic search for query: '{question}' (ticker={ticker}, top_k={top_k})")
        query_vector = self.embedding_model.encode(question)[0]
        results = self.vector_store.search(
            query_vector=query_vector,
            top_k=top_k,
            ticker=ticker,
            document_type=document_type,
            source=source
        )
        return results
