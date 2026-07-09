import ollama
import time
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter

MODEL_NAME = 'nomic-embed-text:latest'

def _get_embedding(text: str) -> list[float]:
    """Internal helper to get embedding from Ollama with retries and validation."""
    max_retries = 3
    backoff = 1
    for attempt in range(max_retries):
        try:
            response = ollama.embed(
                model=MODEL_NAME,
                input=text
            )
            # Ollama returns an EmbedResponse object.
            # The embeddings are in the 'embeddings' attribute as a list of lists.
            if hasattr(response, 'embeddings') and response.embeddings:
                embedding = response.embeddings[0]
            elif isinstance(response, dict) and 'embeddings' in response:
                embedding = response['embeddings'][0]
            elif isinstance(response, dict) and 'embedding' in response:
                embedding = response['embedding']
            else:
                raise ValueError("Ollama returned no embeddings")

            if len(embedding) != 384:
                # Nomic model supports Matryoshka embeddings.
                # We can truncate to 384 and re-normalize.
                if len(embedding) == 768:
                    embedding = embedding[:384]
                else:
                    raise ValueError(f"Unexpected embedding length: {len(embedding)}. Expected 384 or 768.")

            # L2 Normalization: Normalize vector to unit length (length = 1)
            # This is CRITICAL after truncation to maintain cosine similarity accuracy
            vec = np.array(embedding)
            norm = np.linalg.norm(vec)
            if norm > 0:
                embedding = (vec / norm).tolist()
            else:
                embedding = vec.tolist()

            return embedding
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(backoff)
            backoff *= 2

def embed_query(text: str) -> list[float]:
    """Embeds a query text with the required nomic prefix."""
    # Nomic requirement: prepend 'search_query: ' for queries
    return _get_embedding(f"search_query: {text}")

def embed_text(text: str) -> list[list[float]]:
    """Embeds a document by splitting it and prefixing each chunk."""
    document_embeds = []
    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n"],
        chunk_size=1200,
        chunk_overlap=100
    )

    texts = text_splitter.split_text(text)
    for chunk in texts:
        # Nomic requirement: prepend 'search_document: ' for documents
        embedding = _get_embedding(f"search_document: {chunk}")
        document_embeds.append(embedding)

    return document_embeds
