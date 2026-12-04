"""
Qdrant vector store wrapper with collection management, upsert, and metadata filtering.
"""

import logging
import os
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models

logger = logging.getLogger(__name__)


class VectorStoreManager:
    def __init__(self, collection_name: str = "financial_documents"):
        self.collection_name = collection_name
        host = os.getenv("QDRANT_HOST", "localhost")
        port = int(os.getenv("QDRANT_PORT", 6333))
        url = os.getenv("QDRANT_URL")

        if url:
            self.client = QdrantClient(url=url, check_compatibility=False)
        else:
            self.client = QdrantClient(host=host, port=port, check_compatibility=False)

    def ensure_collection(self, vector_size: int = 384):
        collections = self.client.get_collections().collections
        exists = any(c.name == self.collection_name for c in collections)
        if not exists:
            logger.info(f"Creating Qdrant collection: {self.collection_name} with dim {vector_size}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE)
            )

    def upsert_chunks(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]):
        if not chunks or not embeddings:
            return

        vector_size = len(embeddings[0])
        self.ensure_collection(vector_size=vector_size)

        points = []
        for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            point_id = chunk.get("id", i)
            payload = {
                "text": chunk.get("text", ""),
                "ticker": chunk.get("ticker", "").upper(),
                "company": chunk.get("company", ""),
                "source": chunk.get("source", ""),
                "document_type": chunk.get("document_type", ""),
                "published_at": chunk.get("published_at", ""),
                "document_id": chunk.get("document_id", ""),
                "url": chunk.get("url", ""),
                "section": chunk.get("section", "General"),
                "chunk_index": chunk.get("chunk_index", 0)
            }
            points.append(
                models.PointStruct(
                    id=i if isinstance(i, int) else hash(str(i)) % (2**63),
                    vector=vector,
                    payload=payload
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
        logger.info(f"Upserted {len(points)} chunks into Qdrant collection {self.collection_name}")

    def search(
        self,
        query_vector: List[float],
        top_k: int = 10,
        ticker: Optional[str] = None,
        document_type: Optional[str] = None,
        source: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        conditions = []
        if ticker:
            conditions.append(models.FieldCondition(key="ticker", match=models.MatchValue(value=ticker.upper())))
        if document_type:
            conditions.append(models.FieldCondition(key="document_type", match=models.MatchValue(value=document_type)))
        if source:
            conditions.append(models.FieldCondition(key="source", match=models.MatchValue(value=source)))

        query_filter = models.Filter(must=conditions) if conditions else None

        # Compatible with qdrant-client 1.20.x using query_points
        # search_result = self.client.query_points(
        #     collection_name=self.collection_name,
        #     query=query_vector,
        #     query_filter=query_filter,
        #     limit=top_k
        # )

        # points = getattr(search_result, "points", search_result)

        # retrieved = []
        # for res in points:
        #     retrieved.append({
        #         "score": getattr(res, "score", 0.0),
        #         "id": getattr(res, "id", None),
        #         **(getattr(res, "payload", {}) or {})
        #     })
        # return retrieved

        if hasattr(self.client, "query_points"):
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
            )
            points = getattr(search_result, "points", search_result)
        else:
            points = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=top_k,
            )

        retrieved = []
        for res in points:
            retrieved.append({
                "score": getattr(res, "score", 0.0),
                "id": getattr(res, "id", None),
                **(getattr(res, "payload", {}) or {}),
            })
        return retrieved
