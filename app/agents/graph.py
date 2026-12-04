"""
LangGraph workflow orchestrating routing, tool execution, calculations, RAG generation, and verification retry loop.
"""

import logging
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.tools import search_financial_documents, get_price_history
from app.agents.calculations import compute_market_summary
from app.retrieval.router import QueryRouter
from app.retrieval.citations import assign_citations
from app.llm.rag import RAGPipeline
from app.agents.verifier import AnswerVerifier

logger = logging.getLogger(__name__)


def node_route_question(state: AgentState) -> AgentState:
    router = QueryRouter()
    intent = router.route(state["question"])
    state["intent"] = intent
    logger.info(f"Agent routed intent: {intent}")
    return state


def node_execute_tools(state: AgentState) -> AgentState:
    question = state["question"]
    ticker = state.get("ticker")
    intent = state["intent"]

    retrieved = []
    market_prices = []

    if intent in ["rag", "rag_and_market"]:
        retrieved = search_financial_documents(query=question, ticker=ticker, top_k=5)

    if intent in ["market_data", "rag_and_market"]:
        market_prices = get_price_history(ticker=ticker or "AAPL", period="1mo")

    calculations = compute_market_summary(market_prices)

    state["retrieved_documents"] = retrieved
    state["market_data"] = market_prices
    state["calculations"] = calculations
    return state


def node_generate_answer(state: AgentState) -> AgentState:
    pipeline = RAGPipeline()
    result = pipeline.run(question=state["question"], ticker=state.get("ticker"), top_k=5)

    state["draft_answer"] = result["answer"]
    state["sources"] = result["sources"]
    state["contexts"] = result.get("contexts", [])
    return state


def node_verify_answer(state: AgentState) -> AgentState:
    verifier = AnswerVerifier()
    verification = verifier.verify(state["draft_answer"], state["retrieved_documents"])
    
    state["verification_result"] = verification
    state["final_answer"] = state["draft_answer"]
    return state


def decide_to_retry(state: AgentState) -> str:
    verification = state.get("verification_result", {})
    is_supported = verification.get("is_supported", True)
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 1)

    if not is_supported and retry_count < max_retries:
        state["retry_count"] = retry_count + 1
        logger.warning(f"Verification failed. Retrying... (Attempt {state['retry_count']})")
        return "retry"
    return "finalize"


def build_financial_agent_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("router", node_route_question)
    workflow.add_node("tools", node_execute_tools)
    workflow.add_node("generator", node_generate_answer)
    workflow.add_node("verifier", node_verify_answer)

    workflow.set_entry_point("router")
    workflow.add_edge("router", "tools")
    workflow.add_edge("tools", "generator")
    workflow.add_edge("generator", "verifier")

    workflow.add_conditional_edges(
        "verifier",
        decide_to_retry,
        {
            "retry": "tools",
            "finalize": END
        }
    )

    return workflow.compile()
