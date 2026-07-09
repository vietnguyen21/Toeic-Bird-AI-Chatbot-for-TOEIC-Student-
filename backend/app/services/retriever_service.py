import logging
from typing import List, Dict, Any, Optional
from . import embedding_service
from . import similarity_search

# Limit total characters in the retrieved context to avoid overloading the LLM
MAX_CONTEXT_CHARS = 10000

def retrieve_search(
    text: str,
    owner_type: Optional[str] = None,
    user_id: Optional[str] = None,
    document_id: Optional[str] = None,
    top_k: int = 8
) -> List[Dict[str, Any]]:
    """
    Coordinates the retrieval process:
    1. Generates embedding for the query text.
    2. Searches for the most similar chunks in Supabase.
    3. Deduplicates, sorts, and limits the results.
    """

    _logger = logging.getLogger(__name__)
    try:
        chunks = similarity_search.vector_search(
            text=text,
            owner_type=owner_type,
            user_id=user_id,
            document_id=document_id,
            match_count=top_k
        )
    except Exception as e:
        _logger.warning("Similarity search failed: %s", e)
        return []

    if not chunks:
        return []

    # 5.3.6: Sort by similarity (Descending)
    # Note: Supabase RPC match_chunks usually returns them sorted,
    # but we explicitly sort here to be safe.
    chunks.sort(key=lambda x: x.get("similarity", 0), reverse=True)

    # 5.3.7: Deduplicate chunks
    # We use a set of content hashes or the text itself to ensure we don't provide duplicate info.
    seen_texts = set()
    unique_chunks = []
    for chunk in chunks:
        content = chunk.get("chunk_text", "")
        if content not in seen_texts:
            unique_chunks.append(chunk)
            seen_texts.add(content)

    # 5.3.8: Limit context length
    # We accumulate chunks until we hit the MAX_CONTEXT_CHARS limit.
    final_context = []
    current_length = 0

    for chunk in unique_chunks:
        content = chunk.get("chunk_text", "")
        if current_length + len(content) > MAX_CONTEXT_CHARS:
            break
        final_context.append(chunk)
        current_length += len(content)

    return final_context
