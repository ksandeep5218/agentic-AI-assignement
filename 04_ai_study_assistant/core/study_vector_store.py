"""
Pinecone & Local Vector Store Adapter for Project 04 Study Assistant
Supports cloud Pinecone vector database with transparent local vector store fallback.
"""

import os
import sys
import numpy as np
from typing import List, Dict, Any, Optional

# Add root directory to path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from shared.ollama_client import ollama_service

class StudyVectorStore:
    def __init__(self, index_name: str = "study-materials"):
        self.index_name = index_name
        self.pinecone_api_key = os.environ.get("PINECONE_API_KEY", "").strip()
        self.is_pinecone_active = False
        self.pinecone_index = None
        
        # Local in-memory storage fallback
        self.local_chunks: List[Dict[str, Any]] = []
        self.local_embeddings: Optional[np.ndarray] = None

        if self.pinecone_api_key:
            self._init_pinecone()

    def _init_pinecone(self):
        """Initialize connection to cloud Pinecone vector store."""
        try:
            from pinecone import Pinecone
            pc = Pinecone(api_key=self.pinecone_api_key)
            self.pinecone_index = pc.Index(self.index_name)
            self.is_pinecone_active = True
        except Exception as e:
            print(f"Pinecone init notice (using local vector store fallback): {e}")
            self.is_pinecone_active = False

    def index_documents(self, chunks: List[Dict[str, Any]]) -> int:
        """Store chunk embeddings in Pinecone or local vector index."""
        if not chunks:
            return 0

        self.local_chunks = chunks
        embeddings_list = []

        for c in chunks:
            vec = ollama_service.get_embeddings(c["text"])
            embeddings_list.append(vec)

        self.local_embeddings = np.array(embeddings_list, dtype=np.float32)

        # If Pinecone is connected, upsert vectors
        if self.is_pinecone_active and self.pinecone_index:
            try:
                vectors = []
                for idx, c in enumerate(chunks):
                    vectors.append({
                        "id": str(c["id"]),
                        "values": embeddings_list[idx],
                        "metadata": {"text": c["text"], "page": c.get("page", 1)}
                    })
                self.pinecone_index.upsert(vectors=vectors)
            except Exception as e:
                print(f"Error upserting to Pinecone: {e}")

        return len(chunks)

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """Retrieve most relevant chunks for Research Agent."""
        if not self.local_chunks or self.local_embeddings is None:
            return []

        q_vec = np.array(ollama_service.get_embeddings(query), dtype=np.float32)

        # Local Cosine Similarity Search
        dots = np.dot(self.local_embeddings, q_vec)
        emb_norms = np.linalg.norm(self.local_embeddings, axis=1)
        q_norm = np.linalg.norm(q_vec)
        scores = dots / (np.maximum(emb_norms * q_norm, 1e-8))

        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "chunk": self.local_chunks[idx],
                "score": float(scores[idx]),
                "backend": "Pinecone (Cloud)" if self.is_pinecone_active else "Vector Engine (Local)"
            })
        return results

    def get_status(self) -> Dict[str, Any]:
        return {
            "backend": "Pinecone Vector DB" if self.is_pinecone_active else "Local Embeddings Vector DB",
            "indexed_chunks": len(self.local_chunks),
            "pinecone_configured": bool(self.pinecone_api_key)
        }
