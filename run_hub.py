"""
Unified Master Hub & Portfolio Launcher for Agentic AI Assignments
Connects and runs:
- 01: AI Quiz Generator (Port 5001)
- 02: Hybrid RAG Chatbot (Port 5002)
- 03: Multi-Agent IT Service Desk (Port 5003)
- 04: AI Study Assistant (Port 5004)
- Master Hub UI (Port 5000)
"""

import os
import sys
import subprocess
import threading
import time
import requests
from flask import Flask, render_template, jsonify, request

# Ensure UTF-8 output encoding on Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from shared.ollama_client import ollama_service

app = Flask(__name__, template_folder=os.path.join(ROOT_DIR, "templates"))
app.secret_key = "agentic_ai_master_hub_2026"

PROJECTS = {
    "quiz_generator": {
        "id": "quiz_generator",
        "number": "01",
        "title": "AI-Powered Quiz Generator",
        "badge": "LangChain & Vector DB",
        "port": 5001,
        "path": os.path.join(ROOT_DIR, "01_quiz_generator", "app.py"),
        "color": "indigo",
        "icon": "fa-brain",
        "description": "Uploads PDF/TXT documents, creates vector chunks, and prompts Ollama LLM to synthesize MCQs with answer keys, explanations, and interactive score tracking."
    },
    "rag_chatbot": {
        "id": "rag_chatbot",
        "number": "02",
        "title": "Hybrid RAG Chatbot",
        "badge": "FAISS & Hybrid Knowledge",
        "port": 5002,
        "path": os.path.join(ROOT_DIR, "02_rag_chatbot", "app.py"),
        "color": "emerald",
        "icon": "fa-comments",
        "description": "Indexes PDFs into FAISS vector database and answers queries combining verified source excerpts with pre-trained LLM knowledge, providing exact page citations."
    },
    "it_service_desk": {
        "id": "it_service_desk",
        "number": "03",
        "title": "Multi-Agent IT Service Desk",
        "badge": "5 Autonomous Agents & SQLite",
        "port": 5003,
        "path": os.path.join(ROOT_DIR, "03_multi_agent_it_service_desk", "app.py"),
        "color": "blue",
        "icon": "fa-headset",
        "description": "Autonomous multi-agent system (Manager, Troubleshooting, Knowledge, Database, Response) managing employee IT requests, diagnosing issues, and handling escalation vs resolution."
    },
    "study_assistant": {
        "id": "study_assistant",
        "number": "04",
        "title": "AI Study Assistant (CrewAI & Pinecone)",
        "badge": "CrewAI Crew & Grounding",
        "port": 5004,
        "path": os.path.join(ROOT_DIR, "04_ai_study_assistant", "app.py"),
        "color": "purple",
        "icon": "fa-graduation-cap",
        "description": "Multi-agent study workflow (Research Agent -> Analysis Agent -> Review Agent) that extracts vector context and fact-checks answers with zero hallucinations."
    }
}

running_processes = {}

def start_subproject(p_id: str):
    proj = PROJECTS.get(p_id)
    if not proj:
        return False
    if p_id in running_processes and running_processes[p_id].poll() is None:
        return True

    try:
        proc = subprocess.Popen(
            [sys.executable, proj["path"]],
            cwd=os.path.dirname(proj["path"]),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        running_processes[p_id] = proc
        return True
    except Exception as e:
        print(f"Failed to start {p_id}: {e}")
        return False

def check_port_alive(port: int) -> bool:
    try:
        r = requests.get(f"http://127.0.0.1:{port}", timeout=1)
        return r.status_code in [200, 302, 404]
    except Exception:
        return False

@app.route("/")
def hub():
    health = ollama_service.check_health()
    status_map = {}
    for pid, p in PROJECTS.items():
        status_map[pid] = check_port_alive(p["port"])
    return render_template("hub.html", health=health, projects=PROJECTS, status_map=status_map)

@app.route("/api/launch/<project_id>", methods=["POST"])
def launch_project(project_id):
    if project_id not in PROJECTS:
        return jsonify({"success": False, "error": "Unknown project"}), 404
    
    start_subproject(project_id)
    time.sleep(1.5)
    is_up = check_port_alive(PROJECTS[project_id]["port"])
    return jsonify({
        "success": True,
        "is_up": is_up,
        "url": f"http://127.0.0.1:{PROJECTS[project_id]['port']}"
    })

@app.route("/api/launch_all", methods=["POST"])
def launch_all():
    results = {}
    for pid in PROJECTS:
        start_subproject(pid)
    time.sleep(2)
    for pid, p in PROJECTS.items():
        results[pid] = {
            "is_up": check_port_alive(p["port"]),
            "url": f"http://127.0.0.1:{p['port']}"
        }
    return jsonify({"success": True, "projects": results})

@app.route("/api/status", methods=["GET"])
def get_hub_status():
    health = ollama_service.check_health()
    status_map = {}
    for pid, p in PROJECTS.items():
        status_map[pid] = check_port_alive(p["port"])
    return jsonify({
        "ollama": health,
        "projects": status_map
    })

if __name__ == "__main__":
    print("=" * 70)
    print(" [*] AGENTIC AI MASTER HUB LAUNCHER")
    print(" [*] Access Executive Portal at: http://127.0.0.1:5000")
    print("=" * 70)
    # Auto launch background subproject microservices
    for pid in PROJECTS:
        start_subproject(pid)
    app.run(host="0.0.0.0", port=5000, debug=False)
