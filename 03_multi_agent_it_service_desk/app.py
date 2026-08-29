"""
Project 03: Multi-Agent IT Service Desk Web Application
Flask backend providing ticket processing via autonomous agents, SQLite database querying, and live telemetry trace.
"""

import os
import sys
import json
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
from db.models import get_connection, init_db
from agents.orchestrator import orchestrator

app = Flask(__name__)
app.secret_key = "it_service_desk_secret_2026"

init_db()

@app.route("/")
def index():
    health = ollama_service.check_health()
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM employees")
    employees = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT 10")
    tickets = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT count(*) as count FROM knowledge_base")
    kb_count = cursor.fetchone()["count"]

    conn.close()
    return render_template("index.html", health=health, employees=employees, tickets=tickets, kb_count=kb_count)

@app.route("/api/submit_ticket", methods=["POST"])
def submit_ticket():
    data = request.get_json() or {}
    emp_code = data.get("emp_code", "EMP-101")
    request_text = data.get("request_text", "").strip()

    if not request_text:
        return jsonify({"success": False, "error": "Request description is required."}), 400

    try:
        result = orchestrator.process_ticket(request_text=request_text, emp_code=emp_code)
        return jsonify({
            "success": True,
            "data": result
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/tickets", methods=["GET"])
def get_tickets():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets ORDER BY id DESC")
    tickets = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"success": True, "tickets": tickets})

@app.route("/api/knowledge_base", methods=["GET"])
def get_knowledge_base():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM knowledge_base")
    articles = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"success": True, "articles": articles})

if __name__ == "__main__":
    print("=" * 60)
    print(" [*] Project 03: Multi-Agent IT Service Desk on http://127.0.0.1:5003")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5003, debug=True)
