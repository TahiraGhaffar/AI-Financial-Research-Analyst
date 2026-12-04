"""
RAG pipeline orchestrator integrating routing, search, reranking, citations, and LLM generation.
"""

import logging
from typing import List, Dict, Any, Optional
from app.retrieval.search import SemanticSearcher
from app.retrieval.reranker import Reranker
from app.retrieval.citations import assign_citations
from app.retrieval.router import QueryRouter
from app.llm.client import OllamaClient
from app.llm.prompts import format_rag_prompt

logger = logging.getLogger(__name__)


class RAGPipeline:
    def __init__(
        self,
        searcher: Optional[SemanticSearcher] = None,
        reranker: Optional[Reranker] = None,
        router: Optional[QueryRouter] = None,
        llm_client: Optional[OllamaClient] = None
    ):
        self.searcher = searcher or SemanticSearcher()
        self.reranker = reranker or Reranker()
        self.router = router or QueryRouter()
        self.llm_client = llm_client or OllamaClient()

    def run(self, question: str, ticker: Optional[str] = None, top_k: int = 10) -> Dict[str, Any]:
        logger.info(f"Running RAG pipeline for question: '{question}' (ticker={ticker})")
        
        # 1. Route query
        route = self.router.route(question)
        logger.info(f"Query routed to: {route}")

        if route == "market_data":
            return {
                "answer": "Market data query detected. Please use the structured market data tool.",
                "sources": [],
                "route": route,
                "confidence": 1.0
            }

        # 2. Semantic Search (fetch top 20 for reranking)
        candidates = self.searcher.search(question, top_k=max(top_k * 2, 20), ticker=ticker)

        # 3. Rerank to top_k
        reranked = self.reranker.rerank(question, candidates, top_n=top_k)

        # 4. Assign deterministic citations
        annotated_candidates, sources_map = assign_citations(reranked)

        # 5. Format prompt
        system_prompt, user_prompt = format_rag_prompt(question, annotated_candidates)

        # 6. Generate answer via Ollama
        answer = self.llm_client.generate(prompt=user_prompt, system_prompt=system_prompt)

        contexts = []
        for item in annotated_candidates or []:
            if isinstance(item, dict):
                txt = (
                    item.get("text")
                    or item.get("page_content")
                    or item.get("content")
                    or item.get("chunk")
                    or ""
                )
            else:
                txt = (
                    getattr(item, "text", None)
                    or getattr(item, "page_content", None)
                    or getattr(item, "content", None)
                    or getattr(item, "chunk", None)
                    or ""
                )
            if isinstance(txt, str) and txt.strip():
                contexts.append(txt.strip()[:300])

        return {
            "answer": answer,
            "sources": sources_map,
            "contexts": contexts,
            "route": route,
            "confidence": 0.9 if annotated_candidates else 0.3
        }
