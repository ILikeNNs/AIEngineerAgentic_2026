import sqlite3
import re
from datetime import datetime

SQL_DB_FILE = "conversation_logs.db"

def init_sql_db():
    """Creates the SQLite database and logging table safely."""
    conn = sqlite3.connect(SQL_DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            user_question TEXT,
            bot_answer TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contact_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            name TEXT,
            email TEXT,
            message TEXT
        )
    """)
    conn.commit()
    conn.close()

def sanitize_input(text, max_length=1000):
    """
    Sanitizes and truncates input strings to prevent buffer/bloat attacks.
    Removes raw null bytes which can cause unexpected database behavior.
    """
    if not isinstance(text, str):
        return ""
    
    # Remove null characters which can trick string terminators
    text = text.replace('\x00', '')
    
    # Truncate text to prevent long-string Denial of Service (DoS) attacks
    return text[:max_length].strip()

def log_conversation(question, answer):
    """
    Logs a user question and model response using parameterized queries.
    This structure inherently prevents 100% of SQL Injection attacks.
    """
    # 1. Sanitize incoming inputs
    clean_question = sanitize_input(question, max_length=1000)
    clean_answer = sanitize_input(answer, max_length=4000) # LLM responses can be longer
    
    conn = sqlite3.connect(SQL_DB_FILE)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 2. Secure Parameterization: The '?' markers treat inputs strictly as values, 
    # ensuring malicious SQL fragments (e.g., "UNION SELECT") are processed as plain text.
    cursor.execute(
        "INSERT INTO logs (timestamp, user_question, bot_answer) VALUES (?, ?, ?)",
        (timestamp, clean_question, clean_answer)
    )
    
    conn.commit()
    conn.close()


# New tool function: Log structured recruiter info
def log_contact_request(name, email, message):
    """Saves a structured contact request directly into the database."""
    conn = sqlite3.connect(SQL_DB_FILE)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO contact_requests (timestamp, name, email, message) VALUES (?, ?, ?, ?)",
        (timestamp, sanitize_input(name), sanitize_input(email), sanitize_input(message))
    )
    conn.commit()
    conn.close()
    return f"Success: Contact request for {name} has been securely logged."