"""
LangGraph state schema definition for the Financial Research Agent.
"""

from typing import List, Dict, Any, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict):
    question: str
    ticker: Optional[str]
    intent: str
    retrieved_documents: List[Dict[str, Any]]
    market_data: List[Dict[str, Any]]
    calculations: Dict[str, Any]
    sources: List[Dict[str, Any]]
    contexts: List[str]
    draft_answer: str
    verification_result: Dict[str, Any]
    retry_count: int
    max_retries: int
    final_answer: str
