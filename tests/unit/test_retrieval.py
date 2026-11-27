import pytest
from unittest.mock import MagicMock, patch
from app.retrieval.embeddings import LocalEmbeddingModel
from app.retrieval.vector_store import VectorStoreManager
from app.retrieval.search import SemanticSearcher
from app.retrieval.reranker import Reranker


@patch("sentence_transformers.SentenceTransformer")
def test_local_embedding_model(mock_st_cls):
    mock_st = MagicMock()
    import numpy as np
    mock_st.encode.return_value = np.array([[0.1, 0.2, 0.3]])
    mock_st_cls.return_value = mock_st

    embedder = LocalEmbeddingModel(model_name="test-model")
    vecs = embedder.encode("Hello world")

    assert len(vecs) == 1
    assert vecs[0] == [0.1, 0.2, 0.3]
    mock_st.encode.assert_called_once()


def test_reranker_fallback():
    reranker = Reranker(model_name="non-existent")
    reranker._model = "fallback"

    candidates = [
        {"text": "Candidate 1", "score": 0.5},
        {"text": "Candidate 2", "score": 0.9}
    ]

    reranked = reranker.rerank("query", candidates, top_n=1)
    assert len(reranked) == 1
    assert reranked[0]["text"] == "Candidate 2"
