"""
RAG Engine for Project 02
Handles PDF loading, text chunking, FAISS vector indexing, and similarity search.
"""

import os
import sys
from typing import List, Dict, Any, Tuple
import numpy as np
import pypdf

# Add parent directory for shared modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from shared.ollama_client import ollama_service

class RAGEngine:
    def __init__(self):
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.all_chunks: List[Dict[str, Any]] = []
        self.faiss_index = None
        self.chunk_embeddings: List[np.ndarray] = []

    def load_pdf(self, file_path: str, doc_id: str) -> Dict[str, Any]:
        """Extract pages and text from a PDF file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        reader = pypdf.PdfReader(file_path)
        doc_name = os.path.basename(file_path)
        pages_content = []
        full_text = ""

        for page_num, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                pages_content.append({"page": page_num, "text": text})
                full_text += f"\n--- Page {page_num} ---\n" + text

        # Create semantic chunks
        doc_chunks = self._create_chunks(pages_content, doc_id, doc_name)
        
        self.documents[doc_id] = {
            "id": doc_id,
            "filename": doc_name,
            "page_count": len(reader.pages),
            "chunk_count": len(doc_chunks),
            "char_count": len(full_text)
        }

        # Index chunks
        self._index_chunks(doc_chunks)
        return self.documents[doc_id]

    def _create_chunks(self, pages: List[Dict[str, Any]], doc_id: str, doc_name: str, 
                       chunk_size: int = 800, overlap: int = 150) -> List[Dict[str, Any]]:
        """Split document pages into overlapping semantic chunks with metadata."""
        chunks = []
        global_chunk_idx = len(self.all_chunks)

        for page_obj in pages:
            page_num = page_obj["page"]
            text = page_obj["text"]

            paragraphs = text.split("\n\n")
            current_chunk = ""

            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue

                if len(current_chunk) + len(para) <= chunk_size:
                    current_chunk += ("\n" if current_chunk else "") + para
                else:
                    if current_chunk:
                        chunks.append({
                            "chunk_id": f"{doc_id}_{global_chunk_idx}",
                            "doc_id": doc_id,
                            "doc_name": doc_name,
                            "page": page_num,
                            "text": current_chunk.strip()
                        })
                        global_chunk_idx += 1

                    if len(para) > chunk_size:
                        for i in range(0, len(para), chunk_size - overlap):
                            part = para[i:i + chunk_size]
                            chunks.append({
                                "chunk_id": f"{doc_id}_{global_chunk_idx}",
                                "doc_id": doc_id,
                                "doc_name": doc_name,
                                "page": page_num,
                                "text": part.strip()
                            })
                            global_chunk_idx += 1
                        current_chunk = ""
                    else:
                        current_chunk = para

            if current_chunk:
                chunks.append({
                    "chunk_id": f"{doc_id}_{global_chunk_idx}",
                    "doc_id": doc_id,
                    "doc_name": doc_name,
                    "page": page_num,
                    "text": current_chunk.strip()
                })
                global_chunk_idx += 1

        return chunks

    def _index_chunks(self, new_chunks: List[Dict[str, Any]]):
        """Compute embeddings and store in memory."""
        import faiss

        new_embeddings = []
        for chunk in new_chunks:
            emb = ollama_service.get_embeddings(chunk["text"])
            new_embeddings.append(emb)

        new_emb_array = np.array(new_embeddings, dtype=np.float32)
        # Normalize for cosine similarity via inner product
        faiss.normalize_L2(new_emb_array)

        if self.faiss_index is None:
            dim = new_emb_array.shape[1]
            self.faiss_index = faiss.IndexFlatIP(dim)

        self.faiss_index.add(new_emb_array)
        self.all_chunks.extend(new_chunks)
        self.chunk_embeddings.extend(new_embeddings)

    def similarity_search(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        """Retrieve top-k most relevant chunks using FAISS cosine similarity."""
        if not self.all_chunks or self.faiss_index is None:
            return []

        q_emb = np.array([ollama_service.get_embeddings(query)], dtype=np.float32)
        import faiss
        faiss.normalize_L2(q_emb)

        k_val = min(k, len(self.all_chunks))
        distances, indices = self.faiss_index.search(q_emb, k_val)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.all_chunks):
                results.append({
                    "chunk": self.all_chunks[idx],
                    "score": float(distances[0][i])
                })
        return results

    def get_stats(self) -> Dict[str, Any]:
        """Return summary statistics of the RAG index."""
        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.all_chunks),
            "documents": list(self.documents.values())
        }
