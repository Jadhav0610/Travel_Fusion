"""Loads the FAISS index built by build_knowledge_base.py and answers similarity queries.
Used by the backend's Gemini assistant service to ground responses in real project data."""

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

EMBEDDINGS_DIR = Path(__file__).resolve().parents[1] / "embeddings"


class KnowledgeRetriever:
    def __init__(self, embeddings_dir: Path = EMBEDDINGS_DIR):
        index_path = embeddings_dir / "faiss_index.bin"
        metadata_path = embeddings_dir / "chunks_metadata.json"
        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError(
                f"No RAG index at {embeddings_dir}. Run ai/rag/build_knowledge_base.py first."
            )

        self.index = faiss.read_index(str(index_path))
        with open(metadata_path, encoding="utf-8") as f:
            meta = json.load(f)
        self.chunks = meta["chunks"]
        self.model = SentenceTransformer(meta["model"])

    def search(self, query: str, k: int = 5) -> list[dict]:
        query_vec = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_vec)
        scores, indices = self.index.search(query_vec.astype(np.float32), k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = self.chunks[idx]
            results.append({**chunk, "score": round(float(score), 4)})
        return results


_retriever_instance: KnowledgeRetriever | None = None


def get_retriever() -> KnowledgeRetriever:
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = KnowledgeRetriever()
    return _retriever_instance
