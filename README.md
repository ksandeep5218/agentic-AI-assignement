# Agentic AI Assignment Portfolio Suite 🚀

An enterprise-grade, professional implementation of the **4 Agentic AI Assignments**, powered by **Ollama (`llama3.2`)**, **LangChain**, **FAISS / Pinecone**, **SQLite**, and **Flask**.

---

## 🌟 Executive Summary

| Project | Key Technologies | Core Capabilities | Port |
| :--- | :--- | :--- | :---: |
| **01 - AI Quiz Generator** | LangChain, Vector DB, Ollama LLM, Flask | PDF/TXT parsing, semantic chunking, dynamic MCQ generation with explanations, interactive assessment taking & grading | `5001` |
| **02 - Hybrid RAG Chatbot** | FAISS, LangChain, Ollama LLM, Flask | PDF ingestion, dense vector similarity search, hybrid context synthesis (document facts + LLM world knowledge), citations | `5002` |
| **03 - Multi-Agent IT Service Desk** | 5 Autonomous Agents, SQLite, Ollama, Flask | Manager $\rightarrow$ Troubleshooting $\rightarrow$ Knowledge $\rightarrow$ Database $\rightarrow$ Response workflow with auto-resolution vs human escalation | `5003` |
| **04 - AI Study Assistant** | CrewAI Multi-Agent, Pinecone/FAISS, Ollama, Flask | Research Agent $\rightarrow$ Analysis Agent $\rightarrow$ Review Agent pipeline with hallucination checking and groundedness scoring | `5004` |
| **Executive Hub Portal** | Unified Microservices Launcher | Single dashboard to monitor, manage, and launch all 4 microservices simultaneously | `5000` |

---

## 📁 Repository Structure

```text
agentic AI assignment/
│
├── run_hub.py                       # Unified Master Launcher & Executive Dashboard (Port 5000)
├── requirements.txt                 # Project dependencies
├── README.md                        # Documentation and user guide
│
├── shared/
│   ├── __init__.py
│   └── ollama_client.py             # Resilient Ollama client with JSON validation & embeddings
│
├── templates/
│   └── hub.html                     # Master Dashboard UI
│
├── 01_quiz_generator/               # Project 01
│   ├── app.py                       # Flask Server (Port 5001)
│   ├── core/
│   │   ├── document_parser.py       # PDF/TXT extractor and overlapping chunker
│   │   ├── vector_store.py          # Vector embeddings & cosine similarity store
│   │   └── quiz_engine.py           # LangChain MCQ generator with structured schema
│   └── templates/
│       ├── index.html               # Document upload & configuration UI
│       └── take_quiz.html           # Interactive exam UI with score & explanations
│
├── 02_rag_chatbot/                  # Project 02
│   ├── app.py                       # Flask Server (Port 5002)
│   ├── core/
│   │   ├── rag_engine.py            # PDF loader & FAISS indexer
│   │   └── hybrid_retriever.py      # Hybrid QA synthesizer with source citations
│   └── templates/
│       └── index.html               # Modern chatbot UI with document manager
│
├── 03_multi_agent_it_service_desk/  # Project 03
│   ├── app.py                       # Flask Server (Port 5003)
│   ├── db/
│   │   ├── models.py                # SQLite schema (employees, devices, KB, tickets)
│   │   └── seed_data.py             # Realistic IT corporate seed data
│   ├── agents/
│   │   └── orchestrator.py          # Manager, Troubleshooting, KB, DB & Response agents
│   └── templates/
│       └── index.html               # IT Desk UI with live multi-agent step tracer
│
└── 04_ai_study_assistant/           # Project 04
    ├── app.py                       # Flask Server (Port 5004)
    ├── core/
    │   ├── study_vector_store.py    # Pinecone & local vector fallback store
    │   └── crew_workflow.py         # Research -> Analysis -> Review CrewAI pipeline
    └── templates/
        └── index.html               # Study Assistant UI with fact-check verification
```

---

## ⚙️ Prerequisites & Setup

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Verify Ollama LLM
Ensure Ollama is running and `llama3.2` is installed:
```bash
ollama list
# If not pulled:
ollama pull llama3.2
```

---

## 🚀 How to Run

### Option A: Launch the Unified Master Hub (Recommended)
```bash
python run_hub.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser. All 4 projects will automatically be launched in the background.

### Option B: Run Any Project Individually
- **Quiz Generator**: `python 01_quiz_generator/app.py` $\rightarrow$ `http://127.0.0.1:5001`
- **Hybrid RAG Chatbot**: `python 02_rag_chatbot/app.py` $\rightarrow$ `http://127.0.0.1:5002`
- **Multi-Agent IT Service Desk**: `python 03_multi_agent_it_service_desk/app.py` $\rightarrow$ `http://127.0.0.1:5003`
- **AI Study Assistant**: `python 04_ai_study_assistant/app.py` $\rightarrow$ `http://127.0.0.1:5004`

---

## 🧪 Testing Scenarios

### Project 01: Quiz Generator
1. Upload a PDF or paste text into the input field.
2. Select question count (e.g. 5) and difficulty (Medium).
3. Click **Generate Assessment Questions**.
4. Click **Take Quiz Now** to test the interactive exam taker, verify your score, and review answer explanations.

### Project 02: Hybrid RAG Chatbot
1. Upload any PDF in the left sidebar.
2. Ask questions such as *"Summarize the main concepts in this document"* or general domain queries.
3. Observe how the assistant combines verified PDF excerpts (with exact page citations) with foundational LLM reasoning.

### Project 03: Multi-Agent IT Service Desk
1. Choose an employee (e.g., *Sarah Jenkins*).
2. Click the preset: **"VPN is not connecting from home. Getting Gateway Timeout on GlobalProtect."** (matching Slide 5).
3. Click **Dispatch to Multi-Agent Pipeline**.
4. Watch the 5 agents execute in sequence:
   - **Database Agent**: Fetches Sarah's MacBook Pro M3 specs & network profile.
   - **Manager Agent**: Classifies problem as VPN & Network with High Urgency.
   - **Troubleshooting Agent**: Diagnoses DNS cache / gateway issue.
   - **Knowledge Agent**: Matches internal IT runbook.
   - **Response Agent**: Formulates clear steps and marks the ticket `CLOSED / RESOLVED`.
5. Test an escalation scenario (e.g., **"BitLocker 48-digit recovery key prompt"**) to see human escalation to Security Operations (SecOps Tier 3).

### Project 04: AI Study Assistant (CrewAI & Pinecone)
1. Upload study notes or a PDF document.
2. Ask an in-depth concept question.
3. Observe the sequential agent workflow:
   - **Research Agent**: Extracts context from Vector DB.
   - **Analysis Agent**: Synthesizes a structured study explanation.
   - **Review Agent**: Fact-checks claims against the original document, outputs a groundedness score, and guarantees zero hallucinations.
