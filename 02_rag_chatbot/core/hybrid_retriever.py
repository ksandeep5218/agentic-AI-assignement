"""
Hybrid QA Retriever for Project 02
Synthesizes answers combining FAISS document context and LLM pre-trained knowledge.
"""

from typing import List, Dict, Any, Optional
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from shared.ollama_client import ollama_service

class HybridRetriever:
    def __init__(self, model_name: str = "llama3.2:latest"):
        self.model_name = model_name

    def answer_query(self, query: str, retrieved_chunks: List[Dict[str, Any]], 
                     chat_history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """
        Synthesize answer using hybrid knowledge:
        1. Primary evidence from retrieved PDF chunks.
        2. Complementary broader reasoning from LLM pre-trained intelligence.
        """
        citations = []
        context_blocks = []

        for idx, item in enumerate(retrieved_chunks, 1):
            chunk = item["chunk"]
            score = item["score"]
            context_blocks.append(
                f"[Source {idx}] (Document: {chunk['doc_name']}, Page: {chunk['page']})\n{chunk['text']}"
            )
            citations.append({
                "source_id": idx,
                "document": chunk["doc_name"],
                "page": chunk["page"],
                "score": round(score, 3),
                "snippet": chunk["text"][:160] + "..."
            })

        has_docs = len(context_blocks) > 0
        context_str = "\n\n".join(context_blocks) if has_docs else "No specific documents uploaded or matching."

        system_prompt = (
            "You are an intelligent, expert AI Research & Knowledge Assistant equipped with Hybrid Retrieval-Augmented Generation (RAG). "
            "You answer user questions by combining two sources: "
            "1. Verified factual evidence from the uploaded document excerpts provided in the context. "
            "2. Your broader foundation LLM intelligence for explanation, context, and synthesis. "
            "\nGuidelines: "
            "- When citing facts from the document, cite the source number (e.g. [Source 1], [Source 2]). "
            "- Clearly articulate what is directly stated in the document and seamlessly supplement with relevant conceptual context. "
            "- Provide structured, articulate, professional markdown responses with clear headings or bullet points where appropriate."
        )

        history_context = ""
        if chat_history and len(chat_history) > 0:
            history_lines = []
            for msg in chat_history[-4:]:  # last 4 turns
                role = "User" if msg.get("role") == "user" else "Assistant"
                history_lines.append(f"{role}: {msg.get('content')}")
            history_context = "Recent Conversation History:\n" + "\n".join(history_lines) + "\n\n"

        user_prompt = f"""
{history_context}Retrieved Document Context:
\"\"\"
{context_str}
\"\"\"

User Question: {query}

Please provide a comprehensive, accurate response synthesizing both the retrieved document context and your foundational LLM reasoning.
"""

        response_text = ollama_service.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.4
        )

        return {
            "query": query,
            "answer": response_text,
            "citations": citations,
            "used_document_context": has_docs
        }
