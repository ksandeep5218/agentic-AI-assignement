"""
Database Models & SQLite Helper for Multi-Agent IT Service Desk
"""

import sqlite3
import os
from typing import Dict, Any, List, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "it_service_desk.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Employees Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        emp_code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        department TEXT NOT NULL,
        role TEXT NOT NULL,
        location TEXT NOT NULL,
        account_status TEXT DEFAULT 'ACTIVE'
    )
    """)

    # Devices & Hardware Assets Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT UNIQUE NOT NULL,
        emp_code TEXT NOT NULL,
        device_model TEXT NOT NULL,
        os_version TEXT NOT NULL,
        ip_address TEXT,
        mac_address TEXT,
        vpn_profile TEXT,
        security_patch_level TEXT,
        status TEXT DEFAULT 'COMPLIANT',
        FOREIGN KEY(emp_code) REFERENCES employees(emp_code)
    )
    """)

    # Organizational Knowledge Base Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_base (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        issue_title TEXT NOT NULL,
        symptoms TEXT NOT NULL,
        diagnosis TEXT NOT NULL,
        resolution_steps TEXT NOT NULL,
        is_auto_resolvable INTEGER DEFAULT 1,
        keywords TEXT NOT NULL
    )
    """)

    # IT Support Tickets Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_number TEXT UNIQUE NOT NULL,
        emp_code TEXT NOT NULL,
        employee_name TEXT,
        subject TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT,
        urgency TEXT DEFAULT 'MEDIUM',
        status TEXT DEFAULT 'OPEN',
        is_resolved INTEGER DEFAULT 0,
        resolution_notes TEXT,
        escalation_reason TEXT,
        agent_trace_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
