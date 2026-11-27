import pytest
from unittest.mock import patch, MagicMock
from app.agents.calculations import calculate_percentage_change, compute_market_summary
from app.agents.verifier import AnswerVerifier
from app.agents.graph import build_financial_agent_graph


def test_calculate_percentage_change():
    assert calculate_percentage_change(110.0, 100.0) == 10.0
    assert calculate_percentage_change(90.0, 100.0) == -10.0
    assert calculate_percentage_change(100.0, 0.0) == 0.0


def test_compute_market_summary():
    prices = [
        {"close": 100.0},
        {"close": 105.0},
        {"close": 110.0}
    ]
    summary = compute_market_summary(prices)
    assert summary["start_price"] == 100.0
    assert summary["end_price"] == 110.0
    assert summary["percentage_change"] == 10.0
    assert summary["period_high"] == 110.0
    assert summary["period_low"] == 100.0


def test_answer_verifier():
    verifier = AnswerVerifier()
    evidence = [{"doc_id": "DOC_001", "text": "Earnings grew."}]
    
    # Valid answer with citation
    res1 = verifier.verify("Earnings grew [DOC_001].", evidence)
    assert res1["is_supported"] is True

    # Invalid answer lacking citation
    res2 = verifier.verify("Earnings grew without citation.", evidence)
    assert res2["is_supported"] is False


@patch("app.retrieval.search.SemanticSearcher.search")
@patch("app.llm.client.OllamaClient.generate")
def test_agent_graph_execution(mock_generate, mock_search):
    mock_search.return_value = [{"doc_id": "DOC_001", "text": "Apple grew.", "source": "News"}]
    mock_generate.return_value = "Apple grew because of cloud [DOC_001]."

    app = build_financial_agent_graph()
    initial_state = {
        "question": "Why did Apple grow?",
        "ticker": "AAPL",
        "intent": "",
        "retrieved_documents": [],
        "market_data": [],
        "calculations": {},
        "sources": [],
        "draft_answer": "",
        "verification_result": {},
        "retry_count": 0,
        "max_retries": 1,
        "final_answer": ""
    }

    final_state = app.invoke(initial_state)
    assert final_state["final_answer"] != ""
    assert "DOC_001" in final_state["sources"][0]["id"]
