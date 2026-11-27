"""
Chunking module targeting ~500-800 tokens with ~50-100 token overlap.
"""

import logging
from typing import List, Dict, Any, Optional
try:
    import tiktoken
    ENC = tiktoken.get_encoding("cl100k_base")
except Exception:
    ENC = None

logger = logging.getLogger(__name__)


def chunk_text(
    text: str,
    metadata: Dict[str, Any],
    target_chunk_size: int = 600,
    overlap: int = 75
) -> List[Dict[str, Any]]:
    """Splits text into chunks with token target size and overlap, attaching full metadata."""
    if not text:
        return []

    if ENC:
        tokens = ENC.encode(text)
    else:
        # Fallback word-based tokenizer approximation if offline/unavailable
        tokens = text.split()

    chunks = []
    start = 0
    chunk_index = 0

    while start < len(tokens):
        end = start + target_chunk_size
        chunk_tokens = tokens[start:end]

        if ENC:
            chunk_content = ENC.decode(chunk_tokens)
        else:
            chunk_content = " ".join(chunk_tokens)

        chunk_record = {
            "text": chunk_content,
            "chunk_index": chunk_index,
            **metadata
        }
        chunks.append(chunk_record)

        if end >= len(tokens):
            break
        start += (target_chunk_size - overlap)
        chunk_index += 1

    return chunks
