import logging
from supabase import create_client, Client
from typing import Any, Dict, List, Optional
from . import embedding_service

def load_env_file(file_path: str) -> Dict[str, str]:
    """Helper to read key-value pairs from a given .env file."""
    env_vars = {}
    try:
        with open(file_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    # Remove potential quotes around the value
                    value = value.strip().strip("'").strip('"')
                    env_vars[key.strip()] = value
    except FileNotFoundError:
        pass
    return env_vars

env_vars = load_env_file(".env")

url = env_vars.get("SUPABASE_URL")
# Priority: Secret Key -> Publishable Key
key = env_vars.get("SUPABASE_SECRET_KEY") or env_vars.get("SUPABASE_PUBLISHABLE_KEY")

# Fixed: Renamed from Client to supabase_client to avoid shadowing the Client type
# Wrapped in a check to prevent crashes during testing if env vars are missing
supabase_client = None
if url and key:
    supabase_client = create_client(url, key)

def vector_search(text: str, owner_type: Optional[str] = None, user_id: Optional[str] = None, document_id: Optional[str] = None, match_count: int = 8):
    """Performs a similarity search using embeddings and filters."""

    logger = logging.getLogger(__name__)
    logger.debug("Starting vector search with text: %s", text)
    embedding = embedding_service.embed_query(text)
    logger.debug("Vector length: %d, sample: %s", len(embedding), embedding[:5])

    # Fixed: Use 'match_chunks' RPC function instead of raw SQL
    # The RPC function match_chunks should return: chunk_text, metadata, and similarity
    result = supabase_client.rpc(
        "match_chunks",
        {
            "query_embedding": embedding,
            "match_count": match_count,
            "filter_owner_type": owner_type,
            "filter_user_id": user_id,
            "filter_document_id": document_id
        }
    )

    return result
