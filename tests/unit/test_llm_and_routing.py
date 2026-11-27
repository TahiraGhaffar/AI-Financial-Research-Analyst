import pytest
from unittest.mock import MagicMock, patch
from app.retrieval.router import QueryRouter
from app.retrieval.citations import assign_citations
from app.llm.prompts import format_rag_prompt
from app.llm.rag import RAGPipeline


def test_query_router():
    router = QueryRouter()
    assert router.route("What was Apple's closing stock price?") == "market_data"
    assert router.route("Why did NVIDIA's earnings decline?") == "rag"
    assert router.route("What is NVIDIA's stock price and why did earnings drop?") == "rag_and_market"


def test_assign_citations():
    candidates = [
        {"title": "Test Art", "source": "Reuters", "text": "Some text content"}
    ]
    annotated, sources = assign_citations(candidates)
    assert len(annotated) == 1
    assert annotated[0]["doc_id"] == "DOC_001"
    assert len(sources) == 1
    assert sources[0]["id"] == "DOC_001"
    assert sources[0]["title"] == "Test Art"


def test_format_rag_prompt():
    evidence = [{
        "doc_id": "DOC_001",
        "title": "Earnings",
        "source": "Bloomberg",
        "published_at": "2023-10-01",
        "text": "Revenue grew."
    }]
    sys_p, user_p = format_rag_prompt("Why did revenue grow?", evidence)
    assert "DOC_001" in user_p
    assert "Revenue grew." in user_p
    assert "professional ai financial research analyst" in sys_p.lower()


@patch("app.retrieval.search.SemanticSearcher.search")
@patch("app.retrieval.reranker.Reranker.rerank")
@patch("app.llm.client.OllamaClient.generate")
def test_rag_pipeline(mock_generate, mock_rerank, mock_search):
    mock_search.return_value = [{"text": "Sample chunk", "source": "Test"}]
    mock_rerank.return_value = [{"text": "Sample chunk", "source": "Test"}]
    mock_generate.return_value = "Nvidia grew because [DOC_001]."

    pipeline = RAGPipeline()
    result = pipeline.run("Why did Nvidia grow?", ticker="NVDA")

    assert "answer" in result
    assert len(result["sources"]) == 1
    assert result["sources"][0]["id"] == "DOC_001"
    assert result["route"] == "rag"
    mock_generate.assert_called_once()
