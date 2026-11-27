"""
System and RAG grounding prompts ensuring strict evidence adherence and citation usage.
"""

from typing import List, Dict, Any

SYSTEM_RAG_PROMPT = """You are a professional AI Financial Research Analyst.
Answer the user's research question using ONLY the supplied evidence documents.
If the evidence is insufficient or does not contain the answer, state clearly that you do not have enough information.
Do not invent financial facts, metrics, or events.
For every factual claim or assertion, cite the corresponding evidence ID (e.g., [DOC_001], [DOC_002]).
"""

RAG_USER_PROMPT_TEMPLATE = """QUESTION:
{question}

SUPPLIED EVIDENCE:
{evidence_text}

Provide a comprehensive, professional financial analysis answering the question based strictly on the above evidence. Include citations using the format [DOC_XXX].
"""


def format_rag_prompt(question: str, evidence_items: List[Dict[str, Any]]) -> tuple[str, str]:
    evidence_blocks = []
    for item in evidence_items:
        doc_id = item.get("doc_id", "DOC_000")
        title = item.get("title", "No Title")
        source = item.get("source", "Unknown")
        published = item.get("published_at", "Unknown Date")
        text = item.get("text", "")
        
        block = f"[{doc_id}] Title: {title} | Source: {source} | Date: {published}\nContent: {text}"
        evidence_blocks.append(block)

    evidence_text = "\n\n".join(evidence_blocks) if evidence_blocks else "No evidence provided."
    user_prompt = RAG_USER_PROMPT_TEMPLATE.format(question=question, evidence_text=evidence_text)
    return SYSTEM_RAG_PROMPT, user_prompt
