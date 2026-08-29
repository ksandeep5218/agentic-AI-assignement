"""
Project 04: AI Study Assistant Using CrewAI & Pinecone
Flask backend providing document ingestion, vector storage (Pinecone + local), and multi-agent question answering.
"""

import os
import sys
import uuid
import pypdf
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
from core.study_vector_store import StudyVectorStore
from core.crew_workflow import StudyAssistantCrew

app = Flask(__name__)
app.secret_key = "study_assistant_secret_2026"
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

vector_store = StudyVectorStore()
study_crew = StudyAssistantCrew(vector_store)
uploaded_materials = []

def extract_pdf_chunks(filepath: str, doc_name: str) -> list:
    reader = pypdf.PdfReader(filepath)
    chunks = []
    chunk_id = len(vector_store.local_chunks)

    for page_num, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        paras = text.split("\n\n")
        current_chunk = ""

        for p in paras:
            p = p.strip()
            if not p:
                continue
            if len(current_chunk) + len(p) <= 800:
                current_chunk += ("\n" if current_chunk else "") + p
            else:
                if current_chunk:
                    chunks.append({
                        "id": chunk_id,
                        "doc_name": doc_name,
                        "page": page_num,
                        "text": current_chunk
                    })
                    chunk_id += 1
                current_chunk = p
        if current_chunk:
            chunks.append({
                "id": chunk_id,
                "doc_name": doc_name,
                "page": page_num,
                "text": current_chunk
            })
            chunk_id += 1
    return chunks

@app.route("/")
def index():
    health = ollama_service.check_health()
    vstatus = vector_store.get_status()
    return render_template("index.html", health=health, vstatus=vstatus, materials=uploaded_materials)

@app.route("/api/upload_material", methods=["POST"])
def upload_material():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected"}), 400

    doc_id = str(uuid.uuid4())[:8]
    filename = f"{doc_id}_{file.filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        if file.filename.lower().endswith(".pdf"):
            chunks = extract_pdf_chunks(filepath, file.filename)
        else:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            chunks = [{
                "id": len(vector_store.local_chunks),
                "doc_name": file.filename,
                "page": 1,
                "text": content
            }]

        count = vector_store.index_documents(chunks)
        mat_info = {
            "id": doc_id,
            "filename": file.filename,
            "chunks_count": count
        }
        uploaded_materials.append(mat_info)

        return jsonify({
            "success": True,
            "material": mat_info,
            "vstatus": vector_store.get_status()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/ask_crew", methods=["POST"])
def ask_crew():
    data = request.get_json() or {}
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"success": False, "error": "Question cannot be empty."}), 400

    try:
        result = study_crew.execute(question)
        return jsonify({
            "success": True,
            "data": result
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == "__main__":
    print("=" * 60)
    print(" [*] Project 04: AI Study Assistant (CrewAI + Pinecone) on http://127.0.0.1:5004")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5004, debug=True)
