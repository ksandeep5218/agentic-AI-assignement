"""
Document Parser for Quiz Generator
Handles PDF, TXT, and Markdown files and performs smart chunking.
"""

import os
from typing import List, Dict, Any
import pypdf

class DocumentParser:
    @staticmethod
    def extract_text(file_path: str) -> str:
        """Extract plain text from PDF, TXT, or MD files."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        
        if ext == ".pdf":
            text = ""
            try:
                reader = pypdf.PdfReader(file_path)
                for page_idx, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_idx + 1} ---\n" + page_text
            except Exception as e:
                raise RuntimeError(f"Failed to extract text from PDF: {e}")
            return text.strip()

        elif ext in [".txt", ".md", ".csv", ".json", ".log"]:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read().strip()
            except Exception as e:
                raise RuntimeError(f"Failed to read text file: {e}")
        else:
            # Attempt plain text read as fallback
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read().strip()

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
        """Split text into manageable chunks with overlap for embedding/LLM prompt."""
        if not text:
            return []

        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""
        chunk_id = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if len(current_chunk) + len(para) <= chunk_size:
                current_chunk += ("\n\n" if current_chunk else "") + para
            else:
                if current_chunk:
                    chunks.append({
                        "id": chunk_id,
                        "text": current_chunk,
                        "length": len(current_chunk)
                    })
                    chunk_id += 1
                # Handle large paragraphs by slicing
                if len(para) > chunk_size:
                    for i in range(0, len(para), chunk_size - overlap):
                        part = para[i:i + chunk_size]
                        chunks.append({
                            "id": chunk_id,
                            "text": part,
                            "length": len(part)
                        })
                        chunk_id += 1
                    current_chunk = ""
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append({
                "id": chunk_id,
                "text": current_chunk,
                "length": len(current_chunk)
            })

        return chunks
