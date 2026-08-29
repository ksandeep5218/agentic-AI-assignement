"""
Vector Store for Quiz Generator
Stores document chunks and retrieves top-k relevant context chunks.
"""

import numpy as np
from typing import List, Dict, Any, Optional
import sys
import os

# Add parent directory for shared modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from shared.ollama_client import ollama_service

class QuizVectorStore:
    def __init__(self):
        self.chunks: List[Dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None

    def build_index(self, chunks: List[Dict[str, Any]]) -> int:
        """Embed and index chunks."""
        self.chunks = chunks
        if not chunks:
            self.embeddings = None
            return 0

        emb_list = []
        for c in chunks:
            vec = ollama_service.get_embeddings(c["text"])
            emb_list.append(vec)
        
        self.embeddings = np.array(emb_list, dtype=np.float32)
        return len(chunks)

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """Retrieve most relevant chunks for a given query."""
        if not self.chunks or self.embeddings is None or len(self.embeddings) == 0:
            return []

        q_vec = np.array(ollama_service.get_embeddings(query), dtype=np.float32)
        
        # Cosine similarity
        dots = np.dot(self.embeddings, q_vec)
        emb_norms = np.linalg.norm(self.embeddings, axis=1)
        q_norm = np.linalg.norm(q_vec)
        
        # Avoid division by zero
        scores = dots / (np.maximum(emb_norms * q_norm, 1e-8))
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "chunk": self.chunks[idx],
                "score": float(scores[idx])
            })
        return results

    def get_all_context(self, max_chars: int = 6000) -> str:
        """Get concatenated text of chunks within character limits."""
        text = ""
        for c in self.chunks:
            if len(text) + len(c["text"]) > max_chars:
                break
            text += "\n\n" + c["text"]
        return text.strip()
