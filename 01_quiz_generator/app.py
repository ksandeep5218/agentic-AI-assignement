"""
Project 01: AI-Powered Quiz Generator Web Application
Flask backend providing upload, semantic chunking, LLM MCQ generation, interactive quiz taking, and grading.
"""

import os
import sys
import uuid
from flask import Flask, render_template, request, jsonify, redirect, url_for, session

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
from core.document_parser import DocumentParser
from core.vector_store import QuizVectorStore
from core.quiz_engine import QuizEngine

app = Flask(__name__)
app.secret_key = "quiz_generator_secret_key_2026"
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

vector_stores = {}
active_quizzes = {}

quiz_engine = QuizEngine()

@app.route("/")
def index():
    health = ollama_service.check_health()
    return render_template("index.html", health=health)

@app.route("/api/upload", methods=["POST"])
def upload_file():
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
        raw_text = DocumentParser.extract_text(filepath)
        chunks = DocumentParser.chunk_text(raw_text)
        
        vstore = QuizVectorStore()
        vstore.build_index(chunks)
        vector_stores[doc_id] = {
            "vstore": vstore,
            "filename": file.filename,
            "char_count": len(raw_text),
            "chunk_count": len(chunks)
        }

        return jsonify({
            "success": True,
            "doc_id": doc_id,
            "filename": file.filename,
            "char_count": len(raw_text),
            "chunk_count": len(chunks)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/generate_quiz", methods=["POST"])
def generate_quiz():
    data = request.get_json() or {}
    doc_id = data.get("doc_id")
    num_questions = int(data.get("num_questions", 5))
    difficulty = data.get("difficulty", "Medium")
    topic_focus = data.get("topic_focus", "").strip()

    if not doc_id or doc_id not in vector_stores:
        raw_text = data.get("raw_text", "").strip()
        if not raw_text:
            return jsonify({"success": False, "error": "Document or text context is required"}), 400
        context_text = raw_text
    else:
        vstore_data = vector_stores[doc_id]
        vstore = vstore_data["vstore"]
        if topic_focus:
            matched_chunks = vstore.search(topic_focus, top_k=6)
            context_text = "\n\n".join([c["chunk"]["text"] for c in matched_chunks])
        else:
            context_text = vstore.get_all_context(max_chars=6000)

    try:
        questions = quiz_engine.generate_mcqs(
            context_text=context_text,
            num_questions=num_questions,
            difficulty=difficulty,
            topic_focus=topic_focus if topic_focus else None
        )

        if not questions:
            return jsonify({"success": False, "error": "Failed to generate questions from document. Please ensure Ollama is running and try again."}), 500

        quiz_id = str(uuid.uuid4())[:8]
        active_quizzes[quiz_id] = {
            "quiz_id": quiz_id,
            "title": data.get("title") or f"Quiz on {vector_stores.get(doc_id, {}).get('filename', 'Provided Text')}",
            "difficulty": difficulty,
            "questions": questions
        }

        return jsonify({
            "success": True,
            "quiz_id": quiz_id,
            "questions": questions
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/quiz/<quiz_id>")
def take_quiz(quiz_id):
    quiz = active_quizzes.get(quiz_id)
    if not quiz:
        return redirect(url_for("index"))
    return render_template("take_quiz.html", quiz=quiz)

@app.route("/api/grade_quiz", methods=["POST"])
def grade_quiz():
    data = request.get_json() or {}
    quiz_id = data.get("quiz_id")
    user_answers = data.get("answers", {})

    quiz = active_quizzes.get(quiz_id)
    if not quiz:
        return jsonify({"success": False, "error": "Quiz not found"}), 404

    total = len(quiz["questions"])
    correct_count = 0
    detailed_results = []

    for q in quiz["questions"]:
        qid = str(q["id"])
        selected = user_answers.get(qid, "")
        is_correct = (selected.upper() == q["correct_answer"].upper())
        if is_correct:
            correct_count += 1

        detailed_results.append({
            "id": q["id"],
            "question": q["question"],
            "options": q["options"],
            "selected_answer": selected,
            "correct_answer": q["correct_answer"],
            "is_correct": is_correct,
            "explanation": q["explanation"],
            "topic": q.get("topic", "General")
        })

    score_pct = round((correct_count / total) * 100, 1) if total > 0 else 0

    return jsonify({
        "success": True,
        "score_pct": score_pct,
        "correct_count": correct_count,
        "total_questions": total,
        "results": detailed_results
    })

if __name__ == "__main__":
    print("=" * 60)
    print(" [*] Project 01: AI Quiz Generator Starting on http://127.0.0.1:5001")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5001, debug=True)
