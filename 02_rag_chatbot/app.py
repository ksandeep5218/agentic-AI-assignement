"""
Project 02: Hybrid RAG Chatbot Web Application
Flask backend integrating FAISS vector search, LangChain context management, and Ollama LLM.
"""

import os
import sys
import uuid
from flask import Flask, render_template, request, jsonify

# Ensure UTF-8 output encoding on Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Add root directory to path
PROJECT_DIR = os.path.abspath(os.path.dirname(__file__))
ROOT_DIR = os.path.abspath(os.path.join(PROJECT_DIR, ".."))
for p in [PROJECT_DIR, ROOT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from shared.ollama_client import ollama_service
from core.rag_engine import RAGEngine
from core.hybrid_retriever import HybridRetriever

app = Flask(__name__)
app.secret_key = "rag_chatbot_secret_key_2026"
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32MB max

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

rag_engine = RAGEngine()
hybrid_retriever = HybridRetriever()
conversation_history = []

@app.route("/")
def index():
    health = ollama_service.check_health()
    stats = rag_engine.get_stats()
    return render_template("index.html", health=health, stats=stats)

@app.route("/api/upload_pdf", methods=["POST"])
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"success": False, "error": "Only PDF files are supported for RAG indexing."}), 400

    doc_id = str(uuid.uuid4())[:8]
    filename = f"{doc_id}_{file.filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        doc_info = rag_engine.load_pdf(filepath, doc_id)
        return jsonify({
            "success": True,
            "document": doc_info,
            "stats": rag_engine.get_stats()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    message = data.get("message", "").strip()
    top_k = int(data.get("top_k", 4))

    if not message:
        return jsonify({"success": False, "error": "Message cannot be empty."}), 400

    try:
        retrieved_chunks = rag_engine.similarity_search(message, k=top_k)
        result = hybrid_retriever.answer_query(
            query=message,
            retrieved_chunks=retrieved_chunks,
            chat_history=conversation_history
        )

        conversation_history.append({"role": "user", "content": message})
        conversation_history.append({"role": "assistant", "content": result["answer"], "citations": result["citations"]})

        return jsonify({
            "success": True,
            "response": result["answer"],
            "citations": result["citations"],
            "used_document_context": result["used_document_context"]
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/documents", methods=["GET"])
def get_documents():
    return jsonify(rag_engine.get_stats())

@app.route("/api/clear_chat", methods=["POST"])
def clear_chat():
    global conversation_history
    conversation_history = []
    return jsonify({"success": True, "message": "Conversation history cleared."})

if __name__ == "__main__":
    print("=" * 60)
    print(" [*] Project 02: Hybrid RAG Chatbot Starting on http://127.0.0.1:5002")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5002, debug=True)
