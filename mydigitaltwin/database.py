import os
import sqlite3
from contextlib import closing
from datetime import datetime

# Stored next to this script so the same log file is used regardless of working directory
SQL_DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "conversation_logs.db")

def _connect():
    """Opens a connection that is always closed (closing) and committed or rolled back (inner with)."""
    return closing(sqlite3.connect(SQL_DB_FILE))

def init_sql_db():
    """Creates the SQLite database and logging table safely."""
    with _connect() as conn, conn:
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
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 2. Secure Parameterization: The '?' markers treat inputs strictly as values, 
    # ensuring malicious SQL fragments (e.g., "UNION SELECT") are processed as plain text.
    with _connect() as conn, conn:
        conn.execute(
            "INSERT INTO logs (timestamp, user_question, bot_answer) VALUES (?, ?, ?)",
            (timestamp, clean_question, clean_answer)
        )


# New tool function: Log structured recruiter info
def log_contact_request(name, email, message):
    """Saves a structured contact request directly into the database."""
    clean_name = sanitize_input(name)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as conn, conn:
        conn.execute(
            "INSERT INTO contact_requests (timestamp, name, email, message) VALUES (?, ?, ?, ?)",
            (timestamp, clean_name, sanitize_input(email), sanitize_input(message))
        )
    return f"Success: Contact request for {clean_name} has been securely logged."
