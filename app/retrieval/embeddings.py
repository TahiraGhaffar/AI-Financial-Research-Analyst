"""
Local embedding wrapper using sentence-transformers (default: BAAI/bge-small-en-v1.5).
"""

import logging
from typing import List, Union, Optional
import os

logger = logging.getLogger(__name__)


class LocalEmbeddingModel:
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading embedding model: {self.model_name}")
                self._model = SentenceTransformer(self.model_name)
            except Exception as e:
                logger.error(f"Failed to load embedding model {self.model_name}: {e}")
                raise e

    def encode(self, texts: Union[str, List[str]], normalize_embeddings: bool = True) -> List[List[float]]:
        self._load_model()
        if isinstance(texts, str):
            texts = [texts]
        
        embeddings = self._model.encode(texts, normalize_embeddings=normalize_embeddings)
        return embeddings.tolist()
