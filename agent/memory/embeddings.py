"""Ollama embeddings helper for RAG semantic search."""
import requests
import math

OLLAMA_URL = "http://localhost:11434/api/embed"
MODEL = "nomic-embed-text"


def get_embedding(text, model=MODEL):
    """Retrieve an embedding vector for a given text from Ollama."""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": model, "input": text},
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        if "embeddings" in data:
            return data["embeddings"][0]
        return None
    except Exception:
        # Fallback to None if endpoint fails/model not pulled
        return None


def cosine_similarity(a, b):
    """Compute cosine similarity between two vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
