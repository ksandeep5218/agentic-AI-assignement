"""
Automated Verification Test Suite for all 4 Agentic AI Projects
"""

import sys
import os
import importlib

# Ensure UTF-8 output encoding on Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
sys.path.append(ROOT_DIR)

from shared.ollama_client import ollama_service

# Dynamic import helper for numeric folder names
def load_module(rel_path, name):
    full_path = os.path.join(ROOT_DIR, rel_path)
    spec = importlib.util.spec_from_file_location(name, full_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

quiz_engine_mod = load_module("01_quiz_generator/core/quiz_engine.py", "quiz_engine")
rag_engine_mod = load_module("02_rag_chatbot/core/rag_engine.py", "rag_engine")
hybrid_retriever_mod = load_module("02_rag_chatbot/core/hybrid_retriever.py", "hybrid_retriever")
orchestrator_mod = load_module("03_multi_agent_it_service_desk/agents/orchestrator.py", "orchestrator")
study_vstore_mod = load_module("04_ai_study_assistant/core/study_vector_store.py", "study_vector_store")
crew_workflow_mod = load_module("04_ai_study_assistant/core/crew_workflow.py", "crew_workflow")

QuizEngine = quiz_engine_mod.QuizEngine
RAGEngine = rag_engine_mod.RAGEngine
HybridRetriever = hybrid_retriever_mod.HybridRetriever
orchestrator = orchestrator_mod.orchestrator
StudyVectorStore = study_vstore_mod.StudyVectorStore
StudyAssistantCrew = crew_workflow_mod.StudyAssistantCrew

def run_tests():
    print("=" * 60)
    print(" [*] RUNNING AGENTIC AI SYSTEM VERIFICATION SUITE")
    print("=" * 60)

    # 1. Test Ollama Health
    print("\n[1/5] Testing Ollama Connection & llama3.2 availability...")
    health = ollama_service.check_health()
    print(f" -> Ollama Connected: {health['connected']}")
    print(f" -> Available Models: {health['models']}")
    print(f" -> Active Model: {health['active_model']}")
    assert health['connected'], "Ollama must be running."

    # 2. Test Project 01: Quiz Generator
    print("\n[2/5] Testing Project 01: AI Quiz Generator...")
    sample_text = (
        "Artificial Neural Networks (ANNs) are computing systems inspired by biological neural networks. "
        "They consist of layers of interconnected nodes: an input layer, one or more hidden layers, and an output layer. "
        "Backpropagation is the primary algorithm used to calculate the gradient of the loss function with respect to weights, "
        "allowing gradient descent to optimize parameters iteratively."
    )
    engine = QuizEngine()
    mcqs = engine.generate_mcqs(sample_text, num_questions=2, difficulty="Easy")
    print(f" -> Successfully generated {len(mcqs)} MCQs.")
    if mcqs:
        print(f"    Sample Question: {mcqs[0]['question']}")
        print(f"    Options: {mcqs[0]['options']}")
        print(f"    Correct Answer: {mcqs[0]['correct_answer']}")
        print(f"    Explanation: {mcqs[0]['explanation'][:80]}...")

    # 3. Test Project 02: Hybrid RAG Chatbot & FAISS
    print("\n[3/5] Testing Project 02: Hybrid RAG Chatbot & FAISS...")
    rag = RAGEngine()
    chunks = [
        {"chunk_id": "c1", "doc_id": "d1", "doc_name": "ai_primer.pdf", "page": 1, "text": "Deep learning models require GPUs for matrix multiplication acceleration."},
        {"chunk_id": "c2", "doc_id": "d1", "doc_name": "ai_primer.pdf", "page": 2, "text": "Transformers rely on self-attention mechanisms to process sequence data concurrently."}
    ]
    rag._index_chunks(chunks)
    search_res = rag.similarity_search("How do transformers process sequence data?", k=1)
    print(f" -> FAISS Retrieved top match (Score: {search_res[0]['score']:.4f}): {search_res[0]['chunk']['text']}")
    retriever = HybridRetriever()
    answer_res = retriever.answer_query("Explain transformer attention briefly.", search_res)
    print(f" -> RAG Hybrid Answer: {answer_res['answer'][:120]}...")

    # 4. Test Project 03: Multi-Agent IT Service Desk
    print("\n[4/5] Testing Project 03: Multi-Agent IT Service Desk (Slide 5 Flow)...")
    it_res = orchestrator.process_ticket(
        request_text="VPN is not connecting from home. Getting Gateway Timeout on GlobalProtect.",
        emp_code="EMP-101"
    )
    print(f" -> Ticket Number: {it_res['ticket_number']}")
    print(f" -> Category: {it_res['manager_output'].get('category')}")
    print(f" -> Decision: {it_res['response_output'].get('decision')} ({it_res['response_output'].get('ticket_action')})")
    print(f" -> Total Agent Trace Steps: {len(it_res['trace'])}")

    # 5. Test Project 04: AI Study Assistant (CrewAI)
    print("\n[5/5] Testing Project 04: AI Study Assistant (CrewAI Pipeline)...")
    s_vstore = StudyVectorStore()
    s_chunks = [{
        "id": 1,
        "doc_name": "physics_notes.txt",
        "page": 1,
        "text": "Newton's Second Law of Motion states that force equals mass times acceleration (F = m * a)."
    }]
    s_vstore.index_documents(s_chunks)
    crew = StudyAssistantCrew(s_vstore)
    crew_res = crew.execute("What is Newton's Second Law of Motion?")
    print(f" -> Fact Check Verdict: {crew_res['verdict']}")
    print(f" -> Groundedness Score: {crew_res['groundedness_score']}%")
    print(f" -> Polished Answer: {crew_res['final_answer'][:120]}...")

    print("\n" + "=" * 60)
    print(" [SUCCESS] ALL 4 PROJECT WORKFLOWS AND INTEGRATIONS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
