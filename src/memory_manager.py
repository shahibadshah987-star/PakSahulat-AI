import sqlite3
from pathlib import Path
import hashlib
import secrets

DB_PATH = Path("data/pak_sahulat_memory.db")

def init_memory_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        # Short-term session chat history
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Long-term user facts across sessions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_memory (
                user_id TEXT NOT NULL,
                fact TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, fact)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question TEXT,
                answer TEXT,
                rating TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

def save_feedback(session_id: str, question: str, answer: str, rating: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO feedback (session_id, question, answer, rating) VALUES (?, ?, ?, ?)",
            (session_id, question, answer, rating),
        )
def save_turn(session_id: str, role: str, message: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO chat_history (session_id, role, message) VALUES (?, ?, ?)",
            (session_id, role, message),
        )

def get_recent_turns(session_id: str, limit: int = 6) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT role, message FROM chat_history WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    rows.reverse()
    return "\n".join(f"{r.upper()}: {m}" for r, m in rows)

def save_user_fact(user_id: str, fact: str):
    fact = fact.strip()
    if not fact or fact.upper() == "NONE":
        return
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO user_memory (user_id, fact) VALUES (?, ?)",
            (user_id, fact),
        )

def get_user_facts(user_id: str) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT fact FROM user_memory WHERE user_id = ? ORDER BY updated_at DESC LIMIT 10",
            (user_id,),
        ).fetchall()
    return "\n".join(f"- {r[0]}" for r in rows) if rows else "No saved user preferences yet."
def _hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def register_user(username: str, display_name: str, password: str) -> tuple[bool, str]:
    clean_user = username.strip().lower()
    clean_name = display_name.strip() or clean_user
    if len(clean_user) < 3 or len(password) < 4:
        return False, "Username must be 3+ chars and password 4+ chars."
    with sqlite3.connect(DB_PATH) as conn:
        existing = conn.execute(
            "SELECT 1 FROM users WHERE username = ?", (clean_user,)
        ).fetchone()
        if existing:
            return False, "Username already exists. Please sign in instead."
        conn.execute(
            "INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)",
            (clean_user, clean_name, _hash_password(password)),
        )
    return True, f"Account created for {clean_name}."


def authenticate_user(username: str, password: str) -> tuple[bool, str, str]:
    clean_user = username.strip().lower()
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT display_name, password_hash FROM users WHERE username = ?",
            (clean_user,),
        ).fetchone()
    if not row:
        return False, "", "User not found."
    display_name, stored_hash = row
    try:
        salt, expected_digest = stored_hash.split("$", 1)
    except ValueError:
        return False, "", "Invalid stored credential format."
    actual_digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    if actual_digest != expected_digest:
        return False, "", "Incorrect password."
    return True, display_name, f"Signed in as {display_name}."


def get_session_messages(session_id: str) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, role, message FROM chat_history WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
    return [{"id": r[0], "role": r[1], "content": r[2]} for r in rows]


# Initialize tables immediately on import
init_memory_db()

if __name__ == "__main__":
    save_user_fact("citizen_1", "Lives in Peshawar and prefers concise step-by-step answers.")
    save_turn("session_demo", "user", "How do I get an FRC?")
    save_turn("session_demo", "assistant", "You can apply via Pak-Identity or at a NADRA center.")
    print("--- Long-Term Memory ---")
    print(get_user_facts("citizen_1"))
    print("\n--- Short-Term Memory ---")
    print(get_recent_turns("session_demo"))
    print("\n--- Session Messages ---")
    print(get_session_messages("session_demo"))