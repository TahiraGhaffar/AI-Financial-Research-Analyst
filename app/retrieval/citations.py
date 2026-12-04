"""
Deterministic citation assignment and source mapping module.
"""

from typing import List, Dict, Any


def assign_citations(candidates: List[Dict[str, Any]]) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Assigns deterministic DOC_001, DOC_002... IDs to retrieved candidate chunks
    and builds a structured source mapping list.
    """
    annotated_candidates = []
    sources_map = []

    for i, candidate in enumerate(candidates, start=1):
        doc_id = f"DOC_{i:03d}"
        
        # Attach doc_id to candidate
        annotated_item = dict(candidate)
        annotated_item["doc_id"] = doc_id
        annotated_candidates.append(annotated_item)

        # Build clean source mapping
        sources_map.append({
            "id": doc_id,
            "title": candidate.get("title") or candidate.get("heading", "Financial Document"),
            "source": candidate.get("source", "Unknown Source"),
            "url": candidate.get("url", ""),
            "published_at": candidate.get("published_at", "")
            # "text": candidate.get("chunk_text[:2000]", "")  # <-- retrieved chunk text from Qdrant
        })

    return annotated_candidates, sources_map
