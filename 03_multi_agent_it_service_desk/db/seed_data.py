"""
Seed Data for IT Service Desk SQLite Database
Populates realistic IT employees, devices, knowledge articles, and historical tickets.
"""

from models import init_db, get_connection

def seed():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    # Clear existing
    cursor.execute("DELETE FROM employees")
    cursor.execute("DELETE FROM devices")
    cursor.execute("DELETE FROM knowledge_base")
    cursor.execute("DELETE FROM tickets")

    # 1. Employees
    employees = [
        ("EMP-101", "Sarah Jenkins", "sarah.jenkins@company.com", "Engineering", "Senior Software Engineer", "San Francisco (Remote)", "ACTIVE"),
        ("EMP-102", "Michael Chen", "michael.chen@company.com", "Product", "Lead Product Manager", "New York HQ", "ACTIVE"),
        ("EMP-103", "Amina Patel", "amina.patel@company.com", "Finance", "Senior Financial Analyst", "Chicago Office", "ACTIVE"),
        ("EMP-104", "David Rodriguez", "david.rodriguez@company.com", "Sales", "Enterprise Account Executive", "Austin Hub", "ACTIVE"),
        ("EMP-105", "Elena Rostova", "elena.rostova@company.com", "Human Resources", "People Ops Lead", "London Office", "LOCKED_OUT"),
    ]
    cursor.executemany("""
    INSERT INTO employees (emp_code, name, email, department, role, location, account_status)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, employees)

    # 2. Devices
    devices = [
        ("DEV-901", "EMP-101", "MacBook Pro 16 M3", "macOS Sonoma 14.5", "192.168.1.45", "00:1A:2B:3C:4D:5E", "GlobalProtect-Corp-Prod", "Latest (2026.08)", "COMPLIANT"),
        ("DEV-902", "EMP-102", "ThinkPad X1 Carbon Gen 11", "Windows 11 Enterprise 23H2", "10.0.4.112", "A1:B2:C3:D4:E5:F6", "Cisco-AnyConnect-HQ", "Pending Patch (KB5039211)", "WARNING"),
        ("DEV-903", "EMP-103", "Dell Latitude 7440", "Windows 11 Enterprise 23H2", "10.0.8.220", "11:22:33:44:55:66", "GlobalProtect-Finance-VLAN", "Latest (2026.08)", "COMPLIANT"),
        ("DEV-904", "EMP-104", "MacBook Air 15 M2", "macOS Ventura 13.6", "172.16.0.88", "FE:DC:BA:98:76:54", "GlobalProtect-Sales-Direct", "Outdated OS", "NON_COMPLIANT"),
        ("DEV-905", "EMP-105", "Lenovo Yoga Pro 9i", "Windows 11 Pro", "10.0.12.50", "99:88:77:66:55:44", "Cisco-AnyConnect-HQ", "Latest (2026.08)", "COMPLIANT"),
    ]
    cursor.executemany("""
    INSERT INTO devices (device_id, emp_code, device_model, os_version, ip_address, mac_address, vpn_profile, security_patch_level, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, devices)

    # 3. Knowledge Base
    kb_articles = [
        (
            "VPN & Network",
            "VPN is not connecting / Gateway Timeout (GlobalProtect/AnyConnect)",
            "User unable to connect to corporate VPN. Error 'Gateway not reachable' or 'Authentication timeout'.",
            "Commonly caused by DNS cache mismatch, expired Kerberos session ticket, or outdated VPN client certificate.",
            "1. Open Terminal/PowerShell and run: `ipconfig /flushdns` (Windows) or `sudo dscacheutil -flushcache` (macOS).\n2. Restart the GlobalProtect / Cisco service.\n3. Verify MFA push on Authenticator App.\n4. If error persists, reinstall profile from `https://vpn.internal.company.com/portal`.",
            1,
            "vpn, globalprotect, cisco, anyconnect, gateway, timeout, tunnel, remote access, wifi, dns"
        ),
        (
            "Authentication & Access",
            "Account Lockout & Password Reset Self-Service",
            "User gets 'Account is locked' after multiple invalid password attempts.",
            "Active Directory account lockout threshold triggered (5 failed attempts within 15 minutes).",
            "1. Verify employee identity via Registered Work Phone MFA.\n2. Navigate to `https://identity.internal.company.com/unlock`.\n3. Initiate self-service unlock token.\n4. Reset password following complexity policy (14+ characters, mixed case, symbols).",
            1,
            "password, reset, locked, lockout, login, sso, okta, active directory, credentials"
        ),
        (
            "Software & Permissions",
            "Docker / WSL2 Not Starting on Windows 11",
            "Docker Desktop hangs on 'Engine starting' or fails with hypervisor error.",
            "Virtual Machine Platform or WSL kernel outdated / disabled in Windows Features.",
            "1. Run PowerShell as Admin: `wsl --update` and `wsl --shutdown`.\n2. Enable Virtual Machine Platform: `dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart`.\n3. Restart Docker Desktop service.",
            1,
            "docker, wsl, wsl2, virtualization, container, developer tools, hyper-v"
        ),
        (
            "Hardware & Peripherals",
            "Laptop Screen Flickering or External Monitor Undetected on USB-C Dock",
            "Dual external monitors blinking or not waking up from sleep mode.",
            "DisplayLink dock driver crash or DisplayPort Alternate Mode power state desync.",
            "1. Unplug USB-C dock, hold laptop power button for 15 seconds (EC reset).\n2. Update DisplayLink driver from IT Software Center.\n3. Re-plug dock firmly into primary Thunderbolt 4 port.",
            1,
            "monitor, display, dock, docking station, usb-c, thunderbolt, flickering, screen"
        ),
        (
            "Security & Compliance",
            "CrowdStrike Falcon Sensor / BitLocker Recovery Prompt",
            "User prompted for BitLocker 48-digit recovery key during boot or CrowdStrike blocks internal script.",
            "Requires Tier-3 IT Security Escort to access confidential BitLocker Escrow keys.",
            "ESCALATE TO SECURITY OPERATIONS (SecOps Tier 3). Automatic bot resolution is disabled for security safety.",
            0,
            "bitlocker, recovery key, encryption, crowdstrike, falcon, security alert, tamper, virus"
        ),
        (
            "Email & Collaboration",
            "Outlook / Slack Desktop App Disconnected or Search Not Working",
            "Outlook stuck on 'Need Password' or Slack showing connection lost.",
            "OAuth token corruption in Windows Credential Manager or macOS Keychain.",
            "1. Quit Slack & Outlook completely.\n2. Windows: Open Credential Manager -> Windows Credentials -> Remove 'MicrosoftOffice16' & 'Slack' tokens.\n3. macOS: Open Keychain Access -> Delete 'com.tinyspeck.slack' and 'Microsoft Office Credentials'.\n4. Re-launch app and sign in with SSO.",
            1,
            "outlook, email, slack, teams, disconnected, exchange, search, mail"
        )
    ]
    cursor.executemany("""
    INSERT INTO knowledge_base (category, issue_title, symptoms, diagnosis, resolution_steps, is_auto_resolvable, keywords)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, kb_articles)

    # 4. Sample Seed Ticket
    cursor.execute("""
    INSERT INTO tickets (ticket_number, emp_code, employee_name, subject, description, category, urgency, status, is_resolved, resolution_notes)
    VALUES ('INC-8021', 'EMP-101', 'Sarah Jenkins', 'VPN is not connecting from home network', 'Getting Gateway Timeout on GlobalProtect since this morning', 'VPN & Network', 'HIGH', 'CLOSED', 1, 'Resolved by flushing DNS and resetting local adapter.')
    """)

    conn.commit()
    conn.close()
    print("Database seeded with sample employees, devices, knowledge articles, and tickets.")

if __name__ == "__main__":
    seed()
