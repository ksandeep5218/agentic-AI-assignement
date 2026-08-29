"""
Multi-Agent Orchestrator for IT Service Desk
Implements the 5 specialized agents:
- Manager Agent
- Troubleshooting Agent
- Knowledge Agent
- Database Agent
- Response Agent
Follows the exact architecture from Slide 5.
"""

import json
import logging
import sqlite3
import os
import sys
import uuid
from typing import Dict, Any, List, Optional

# Add parent directories to path
PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_DIR = os.path.abspath(os.path.join(PROJECT_DIR, ".."))
for p in [PROJECT_DIR, ROOT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from shared.ollama_client import ollama_service
from db.models import get_connection

logger = logging.getLogger("ITOrchestrator")

class ManagerAgent:
    """Classifies the issue, determines urgency, and sets up routing."""
    def process(self, request_text: str, emp_code: str) -> Dict[str, Any]:
        prompt = f"""
You are the IT Service Desk Manager Agent.
Analyze the employee IT request below and extract structured classification details.

Employee Code: {emp_code}
Request: "{request_text}"

Return strictly a JSON object with:
{{
  "category": "VPN & Network | Authentication & Access | Software & Permissions | Hardware & Peripherals | Security & Compliance | Other",
  "urgency": "LOW | MEDIUM | HIGH | CRITICAL",
  "issue_summary": "Concise 1-sentence issue summary",
  "routing_notes": "Why this needs technical diagnosis"
}}
"""
        resp = ollama_service.generate(prompt=prompt, temperature=0.2, json_mode=True)
        try:
            cleaned = resp.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1].replace("json", "").strip()
            data = json.loads(cleaned)
            return data
        except Exception:
            return {
                "category": "VPN & Network" if "vpn" in request_text.lower() else "General IT",
                "urgency": "HIGH" if "urgent" in request_text.lower() or "blocked" in request_text.lower() else "MEDIUM",
                "issue_summary": request_text[:80],
                "routing_notes": "Standard automated routing"
            }

class TroubleshootingAgent:
    """Diagnoses technical root causes and suggests remediation actions."""
    def process(self, request_text: str, manager_output: Dict[str, Any], device_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        device_context = f"Device OS: {device_info.get('os_version', 'Unknown')}, Model: {device_info.get('device_model', 'Unknown')}, VPN Profile: {device_info.get('vpn_profile', 'None')}" if device_info else "No device info registered."
        
        prompt = f"""
You are the IT Troubleshooting Agent.
Perform root cause analysis and identify diagnostic tests for this issue.

Employee Issue: "{request_text}"
Category: {manager_output.get('category')}
Device Context: {device_context}

Return strictly a JSON object with:
{{
  "probable_root_causes": ["Cause 1", "Cause 2"],
  "recommended_diagnostics": ["Step 1", "Step 2"],
  "search_keywords": "comma separated keywords for knowledge base search"
}}
"""
        resp = ollama_service.generate(prompt=prompt, temperature=0.3, json_mode=True)
        try:
            cleaned = resp.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1].replace("json", "").strip()
            return json.loads(cleaned)
        except Exception:
            return {
                "probable_root_causes": ["Network configuration mismatch or stale DNS cache"],
                "recommended_diagnostics": ["Flush DNS cache", "Restart network adapter"],
                "search_keywords": manager_output.get("category", "vpn network")
            }

class KnowledgeAgent:
    """Searches organization knowledge base for internal runbooks."""
    def search(self, keywords: str, category: str) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        
        query_words = [w.strip() for w in keywords.replace(",", " ").split() if len(w.strip()) > 2]
        
        cursor.execute("SELECT * FROM knowledge_base")
        rows = cursor.fetchall()
        
        matched_articles = []
        for r in rows:
            row_dict = dict(r)
            score = 0
            kb_text = f"{row_dict['category']} {row_dict['issue_title']} {row_dict['keywords']} {row_dict['symptoms']}".lower()
            
            if category.lower() in row_dict['category'].lower():
                score += 3
            for word in query_words:
                if word.lower() in kb_text:
                    score += 1
                    
            if score > 0:
                row_dict["match_score"] = score
                matched_articles.append(row_dict)

        matched_articles.sort(key=lambda x: x["match_score"], reverse=True)
        conn.close()
        return matched_articles[:2]

class DatabaseAgent:
    """Queries employee, device, and ticket records from SQLite."""
    def lookup(self, emp_code: str) -> Dict[str, Any]:
        conn = get_connection()
        cursor = conn.cursor()

        # Employee info
        cursor.execute("SELECT * FROM employees WHERE emp_code = ?", (emp_code,))
        emp_row = cursor.fetchone()
        employee = dict(emp_row) if emp_row else None

        # Device info
        cursor.execute("SELECT * FROM devices WHERE emp_code = ?", (emp_code,))
        dev_row = cursor.fetchone()
        device = dict(dev_row) if dev_row else None

        # Previous tickets
        cursor.execute("SELECT * FROM tickets WHERE emp_code = ? ORDER BY id DESC LIMIT 3", (emp_code,))
        tickets = [dict(t) for t in cursor.fetchall()]

        conn.close()
        return {
            "employee": employee,
            "device": device,
            "recent_tickets": tickets
        }

class ResponseAgent:
    """Prepares the final structured solution or triggers human escalation."""
    def synthesize(self, request_text: str, manager_out: Dict[str, Any], 
                   troubleshoot_out: Dict[str, Any], kb_articles: List[Dict[str, Any]], 
                   db_info: Dict[str, Any]) -> Dict[str, Any]:
        
        can_auto_resolve = True
        if not kb_articles:
            can_auto_resolve = False
        elif any(art.get("is_auto_resolvable") == 0 for art in kb_articles):
            can_auto_resolve = False
            
        emp_name = db_info.get("employee", {}).get("name", "Employee") if db_info.get("employee") else "Employee"
        dev_info = db_info.get("device", {})

        prompt = f"""
You are the IT Response Agent.
Based on the multi-agent findings, craft the final response for employee {emp_name}.

Employee Issue: "{request_text}"
Auto-Resolvable Flag: {can_auto_resolve}
Device: {dev_info.get('device_model', 'Standard Workstation')} ({dev_info.get('os_version', 'OS')})
Troubleshooting Diagnosis: {json.dumps(troubleshoot_out)}
Knowledge Runbooks: {json.dumps(kb_articles)}

Return strictly a JSON object:
{{
  "decision": "{'RESOLVED' if can_auto_resolve else 'ESCALATED'}",
  "headline": "Clear status header",
  "solution_steps": ["Step 1", "Step 2", "Step 3"],
  "escalation_team": "{'None (Resolved by Agent)' if can_auto_resolve else 'Tier 2 IT Infrastructure / Security Operations'}",
  "employee_message": "Polite, structured final message formatted for the employee with exact instructions.",
  "ticket_action": "{'Close Ticket' if can_auto_resolve else 'Assign to Human Agent'}"
}}
"""
        resp = ollama_service.generate(prompt=prompt, temperature=0.3, json_mode=True)
        try:
            cleaned = resp.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1].replace("json", "").strip()
            return json.loads(cleaned)
        except Exception:
            return {
                "decision": "RESOLVED" if can_auto_resolve else "ESCALATED",
                "headline": "Automated IT Resolution" if can_auto_resolve else "Escalated to Human IT Support",
                "solution_steps": kb_articles[0].get("resolution_steps", "").split("\n") if kb_articles else ["Contact IT Helpdesk"],
                "escalation_team": "None" if can_auto_resolve else "Tier 2 Helpdesk",
                "employee_message": f"Hello {emp_name},\n\nPlease follow the troubleshooting steps provided in the ticket.",
                "ticket_action": "Close Ticket" if can_auto_resolve else "Assign to Human Agent"
            }

class ITServicedeskOrchestrator:
    def __init__(self):
        self.manager = ManagerAgent()
        self.troubleshooting = TroubleshootingAgent()
        self.knowledge = KnowledgeAgent()
        self.database = DatabaseAgent()
        self.response = ResponseAgent()

    def process_ticket(self, request_text: str, emp_code: str = "EMP-101") -> Dict[str, Any]:
        trace = []

        # 1. Database Agent: Fetch employee and device profile
        db_info = self.database.lookup(emp_code)
        trace.append({
            "step": 1,
            "agent": "Database Agent",
            "icon": "fa-database",
            "action": f"Queried employee ({emp_code}) & hardware records",
            "output": {
                "employee": db_info.get("employee"),
                "device": db_info.get("device")
            }
        })

        # 2. Manager Agent: Understand request & classify
        manager_out = self.manager.process(request_text, emp_code)
        trace.append({
            "step": 2,
            "agent": "Manager Agent",
            "icon": "fa-user-tie",
            "action": f"Classified request as [{manager_out.get('category')}] with [{manager_out.get('urgency')}] urgency",
            "output": manager_out
        })

        # 3. Troubleshooting Agent: Root cause diagnosis
        troubleshoot_out = self.troubleshooting.process(request_text, manager_out, db_info.get("device"))
        trace.append({
            "step": 3,
            "agent": "Troubleshooting Agent",
            "icon": "fa-screwdriver-wrench",
            "action": "Diagnosed probable root causes and generated remediation steps",
            "output": troubleshoot_out
        })

        # 4. Knowledge Agent: Search internal runbooks
        keywords = troubleshoot_out.get("search_keywords", manager_out.get("category", "vpn"))
        kb_articles = self.knowledge.search(keywords, manager_out.get("category", ""))
        trace.append({
            "step": 4,
            "agent": "Knowledge Agent",
            "icon": "fa-book-bookmark",
            "action": f"Retrieved {len(kb_articles)} matching organizational runbooks",
            "output": kb_articles
        })

        # 5. Response Agent: Decide Problem Solved (YES/NO) and create final outcome
        response_out = self.response.synthesize(
            request_text=request_text,
            manager_out=manager_out,
            troubleshoot_out=troubleshoot_out,
            kb_articles=kb_articles,
            db_info=db_info
        )
        trace.append({
            "step": 5,
            "agent": "Response Agent",
            "icon": "fa-circle-check",
            "action": f"Outcome: {response_out.get('decision')} -> {response_out.get('ticket_action')}",
            "output": response_out
        })

        # Record ticket in SQLite
        ticket_number = f"INC-{uuid.uuid4().hex[:4].upper()}"
        is_resolved = 1 if response_out.get("decision") == "RESOLVED" else 0
        status = "CLOSED" if is_resolved else "ESCALATED"
        emp_name = db_info.get("employee", {}).get("name", "Unknown Employee") if db_info.get("employee") else "Unknown"

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO tickets (
            ticket_number, emp_code, employee_name, subject, description, 
            category, urgency, status, is_resolved, resolution_notes, 
            escalation_reason, agent_trace_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticket_number,
            emp_code,
            emp_name,
            manager_out.get("issue_summary", request_text[:50]),
            request_text,
            manager_out.get("category", "General IT"),
            manager_out.get("urgency", "MEDIUM"),
            status,
            is_resolved,
            response_out.get("employee_message"),
            response_out.get("escalation_team") if not is_resolved else None,
            json.dumps(trace)
        ))
        conn.commit()
        conn.close()

        return {
            "ticket_number": ticket_number,
            "status": status,
            "is_resolved": is_resolved,
            "manager_output": manager_out,
            "troubleshoot_output": troubleshoot_out,
            "kb_articles": kb_articles,
            "db_info": db_info,
            "response_output": response_out,
            "trace": trace
        }

orchestrator = ITServicedeskOrchestrator()
