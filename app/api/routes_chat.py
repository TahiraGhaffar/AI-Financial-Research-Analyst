"""
Chat and agent execution API routes.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.agents.graph import build_financial_agent_graph
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="Research question")
    ticker: Optional[str] = Field(None, max_length=10, description="Stock ticker symbol")
    start_date: Optional[str] = Field(None, max_length=20)
    end_date: Optional[str] = Field(None, max_length=20)
    stream: Optional[bool] = False


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    market_data: List[Dict[str, Any]]
    contexts: List[str] = []
    calculations: Dict[str, Any]
    confidence: float
    route: Optional[str] = None


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest):
    try:
        agent_app = build_financial_agent_graph()
        initial_state = {
            "question": payload.question,
            "ticker": payload.ticker or "AAPL",
            "intent": "",
            "retrieved_documents": [],
            "market_data": [],
            "calculations": {},
            "sources": [],
            "contexts": [],
            "draft_answer": "",
            "verification_result": {},
            "retry_count": 0,
            "max_retries": 1,
            "final_answer": ""
        }
        res = agent_app.invoke(initial_state)
        return {
            "answer": res.get("final_answer") or res.get("draft_answer", "No answer generated."),
            "sources": res.get("sources", []),
            "contexts": res.get("contexts", []),
            "market_data": res.get("market_data", []),
            "calculations": res.get("calculations", {}),
            "confidence": 0.9 if res.get("sources") else 0.4,
            "route": res.get("intent", "rag")
        }
    except Exception as e:
        logger.error(f"Error processing chat request: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error processing financial research query.")
