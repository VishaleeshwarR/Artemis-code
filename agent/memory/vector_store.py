"""Simple JSON-based vector store for persistent semantic memory (RAG)."""
import json
import os
from agent.memory.embeddings import get_embedding, cosine_similarity

DEFAULT_STORE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "memory", "knowledge.json"
)


class VectorStore:
    """Manages text embeddings saved to a local JSON file."""

    def __init__(self, store_path=DEFAULT_STORE):
        self.store_path = store_path
        self.entries = []
        self._load()

    def _load(self):
        if os.path.exists(self.store_path):
            try:
                with open(self.store_path, "r", encoding="utf-8") as f:
                    self.entries = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.entries = []

    def _save(self):
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        with open(self.store_path, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, indent=2)

    def add(self, text, metadata=None):
        """Fetch embedding for text and add to the local JSON DB."""
        embedding = get_embedding(text)
        if embedding is None:
            return False
        self.entries.append({
            "text": text,
            "embedding": embedding,
            "metadata": metadata or {}
        })
        self._save()
        return True

    def search(self, query, top_k=3):
        """Retrieve top_k most similar entries to the query."""
        if not self.entries:
            return []
        query_emb = get_embedding(query)
        if query_emb is None:
            return []

        scored = []
        for item in self.entries:
            emb = item.get("embedding")
            if emb:
                sim = cosine_similarity(query_emb, emb)
                scored.append((sim, item["text"], item.get("metadata", {})))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"score": s, "text": t, "metadata": m}
            for s, t, m in scored[:top_k]
        ]

    def add_solution(self, task, solution):
        """Record a task solution."""
        text = f"Task: {task}\nSolution: {solution}"
        return self.add(text, {"category": "solution"})
