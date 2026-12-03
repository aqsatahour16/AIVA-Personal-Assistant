import json
import re
import sqlite3
import uuid

from datetime import datetime, timezone
from contextlib import contextmanager

from config import STATE_DIR
from guardrails import redact_sensitive


MAX_HISTORY_MESSAGES = 8
MAX_MESSAGE_CHARS = 24000
MAX_MEMORY_CHARS = 1000


# Generate timestamps

def timestamp():
    return datetime.now(timezone.utc).isoformat()


# Create separate memory databases

@contextmanager
def connect_memory(mode="demo"):

    if mode not in {"demo", "personal", "professor"}:
        raise ValueError("Invalid operating mode.")

    folder = STATE_DIR / mode
    folder.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        folder / "memory.db"
    )

    connection.row_factory = sqlite3.Row

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.commit()

        yield connection

    finally:
        connection.close()


# Create a new conversation session

def create_session():

    return "SESSION-" + uuid.uuid4().hex[:12]


# Save a conversation message

def save_message(
    session_id,
    role,
    content,
    mode="demo"
):

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role.")

    if not isinstance(session_id, str) or not session_id:
        raise ValueError("Invalid session ID.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message cannot be empty.")

    safe_content = redact_sensitive(content)

    safe_content = safe_content[:MAX_MESSAGE_CHARS]

    with connect_memory(mode) as connection:

        with connection:

            connection.execute("""
                INSERT INTO conversations (
                    session_id,
                    role,
                    content,
                    created_at
                )
                VALUES (?, ?, ?, ?)
            """, (
                session_id,
                role,
                safe_content,
                timestamp()
            ))

    return {
        "status": "saved",
        "session_id": session_id,
        "role": role
    }


# Retrieve recent conversation history

def get_history(
    session_id,
    mode="demo",
    limit=MAX_HISTORY_MESSAGES
):

    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("Invalid history limit.")

    with connect_memory(mode) as connection:

        rows = connection.execute("""
            SELECT role, content
            FROM conversations
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (
            session_id,
            limit
        )).fetchall()

    return [
        dict(row) for row in reversed(rows)
    ]


# Retrieve available conversation sessions

def list_sessions(mode="demo"):

    with connect_memory(mode) as connection:

        rows = connection.execute("""
            SELECT
                session_id,
                COUNT(*) AS message_count,
                MAX(created_at) AS last_updated
            FROM conversations
            GROUP BY session_id
            ORDER BY last_updated DESC
        """).fetchall()

    return [dict(row) for row in rows]


# Store an explicitly approved long-term memory
# This function must only be called by the trusted UI
# after the human reviews and approves the memory.
# Never expose it directly as an AI-callable tool.

def save_approved_memory(
    category,
    content,
    mode="demo"
):

    allowed_categories = {
        "preference",
        "academic",
        "work",
        "lifestyle",
        "travel",
        "communication",
        "goal"
    }

    if category not in allowed_categories:
        raise ValueError("Invalid memory category.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Memory cannot be empty.")

    if len(content) > MAX_MEMORY_CHARS:
        raise ValueError("Memory exceeds length limit.")

    safe_content = redact_sensitive(content)

    memory_id = "MEM-" + uuid.uuid4().hex[:12]

    with connect_memory(mode) as connection:

        with connection:

            connection.execute("""
                INSERT INTO memories
                VALUES (?, ?, ?, ?)
            """, (
                memory_id,
                category,
                safe_content,
                timestamp()
            ))

    return {
        "status": "saved",
        "memory_id": memory_id,
        "category": category,
        "content": safe_content
    }


# Retrieve saved long-term memories

def get_memories(mode="demo", category=None):

    with connect_memory(mode) as connection:

        if category is None:

            rows = connection.execute("""
                SELECT * FROM memories
                ORDER BY created_at DESC
            """).fetchall()

        else:

            rows = connection.execute("""
                SELECT * FROM memories
                WHERE category = ?
                ORDER BY created_at DESC
            """, (category,)).fetchall()

    return [
        {
            **dict(row),
            "source": "memory:" + row["id"]
        }
        for row in rows
    ]


# Search saved memories using keywords

def search_memory(query, mode="demo", limit=5):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(limit, int) or not 1 <= limit <= 10:
        raise ValueError("Invalid search limit.")

    stopwords = {"what", "when", "where", "which", "who", "how", "do", "does", "did", "my", "me", "i", "a", "an", "the", "is", "are", "was", "were", "you", "your", "to", "of", "for", "in", "on", "and", "about", "please", "can", "could", "would", "it", "that"}
    keywords = set(re.findall(r"[a-z0-9]+", query.lower())) - stopwords

    memories = get_memories(mode)

    results = []

    for memory in memories:

        content = (
            memory["category"]
            + " "
            + memory["content"]
        ).lower()

        words = set(re.findall(r"[a-z0-9]+", content))
        score = len(keywords & words)

        if score > 0:

            results.append({
                **memory,
                "match_score": score
            })

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return {
        "query": query,
        "matches": results[:limit],
        "total_matches": len(results[:limit]),
        "search_type": "keyword"
    }


# Delete a selected memory
# Human-controlled function only

def delete_memory(memory_id, mode="demo"):

    with connect_memory(mode) as connection:

        with connection:

            result = connection.execute("""
                DELETE FROM memories
                WHERE id = ?
            """, (memory_id,))

    return {
        "memory_id": memory_id,
        "status": (
            "deleted" if result.rowcount == 1
            else "not found"
        )
    }


# Clear a selected conversation
# Human-controlled function only

def clear_conversation(session_id, mode="demo"):

    with connect_memory(mode) as connection:

        with connection:

            result = connection.execute("""
                DELETE FROM conversations
                WHERE session_id = ?
            """, (session_id,))

    return {
        "session_id": session_id,
        "messages_deleted": result.rowcount
    }


# Initialize memory storage

if __name__ == "__main__":

    print("\nAIVA - Persistent Memory")
    print("-" * 45)

    for mode in ("demo", "personal", "professor"):

        with connect_memory(mode):
            pass

        print(
            f"[SUCCESS] {mode.upper()} "
            "memory database initialized."
        )

    print("-" * 45)
    print("Memory system initialized successfully.")


def get_full_history(session_id, mode="demo"):

    with connect_memory(mode) as connection:

        rows = connection.execute("""
            SELECT role, content
            FROM conversations
            WHERE session_id = ?
            ORDER BY id ASC
        """, (session_id,)).fetchall()

    return [dict(row) for row in rows]


def ensure_titles(connection):

    connection.execute("""
        CREATE TABLE IF NOT EXISTS conversation_titles (
            session_id TEXT PRIMARY KEY,
            title TEXT NOT NULL
        )
    """)


def generate_title(messages):

    import re

    greetings = {
        "hi", "hey", "hello", "hey aiva",
        "hello aiva", "good morning",
        "good evening", "yes", "no",
        "okay", "ok", "thanks", "thank you"
    }

    questions = [
        item["content"].strip()
        for item in messages
        if item["role"] == "user"
        and item["content"].strip().lower().rstrip("!.?")
        not in greetings
    ]

    if not questions:
        return "New conversation"

    ignored = {
        "yes please",
        "yes approve it",
        "approve",
        "confirm",
        "go ahead",
        "how are you",
        "what can you do",
        "what is your name",
        "who are you"
    }

    substantive = [
        question
        for question in questions
        if question.lower().rstrip("!.?")
        not in ignored
    ]

    first = (
        substantive[0]
        if substantive
        else questions[0]
    )

    text = first.lower()

    topics = [
        (
            r"\bcoffee meeting\b",
            "Coffee Meeting Planning"
        ),
        (
            r"\b(gym|fitness|workout)\b",
            "Fitness and Gym Planning"
        ),
        (
            r"\b(grocery|groceries)\b",
            "Grocery Budget Update"
        ),
        (
            r"\b(budget|expense|expenses|income|spending)\b",
            "Monthly Budget Planning"
        ),
        (
            r"\b(new york|nyc)\b",
            "New York Trip Planning"
        ),
        (
            r"\b(travel|trip|flight|hotel|packing)\b",
            "Travel Planning"
        ),
        (
            r"\b(exam|exams|finals|midterm)\b",
            "Exam Preparation"
        ),
        (
            r"\b(ai project|artificial intelligence)\b",
            "AI Project Planning"
        ),
        (
            r"\b(project|assignment|homework)\b",
            "Project and Assignment Planning"
        ),
        (
            r"\b(work shift|work schedule)\b",
            "Work Schedule Planning"
        ),
        (
            r"\b(task|tasks|remind me)\b",
            "Daily Task Management"
        ),
        (
            r"\b(schedule|calendar|appointment)\b",
            "Schedule Management"
        ),
        (
            r"\b(email|message|letter)\b",
            "Communication and Writing"
        ),
        (
            r"\b(health|diet|nutrition|meal)\b",
            "Health and Wellness"
        )
    ]

    for pattern, title in topics:
        if re.search(pattern, text):
            return title

    clean = re.sub(
        r"^(hey\s+)?aiva[,\s]+",
        "",
        first,
        flags=re.IGNORECASE
    )

    clean = re.sub(
        r"^(please|can you|could you|help me)\s+",
        "",
        clean,
        flags=re.IGNORECASE
    )

    clean = " ".join(clean.split()[:7])

    return clean[:65].rstrip(".,!?").capitalize() or "Conversation"


def named_sessions(mode="demo"):

    sessions = list_sessions(mode)

    with connect_memory(mode) as connection:

        ensure_titles(connection)

        rows = connection.execute("""
            SELECT session_id, title
            FROM conversation_titles
        """).fetchall()

        titles = {
            row["session_id"]: row["title"]
            for row in rows
        }

        connection.commit()

    for session in sessions:

        sid = session["session_id"]

        session["title"] = titles.get(sid) or generate_title(
            get_full_history(sid, mode)
        )

    return sessions


def rename_session(session_id, title, mode="demo"):

    title = redact_sensitive(title.strip())

    if not title or len(title) > 80:
        raise ValueError("Enter a title of 1 to 80 characters.")

    with connect_memory(mode) as connection:

        ensure_titles(connection)

        exists = connection.execute("""
            SELECT 1 FROM conversations
            WHERE session_id = ?
            LIMIT 1
        """, (session_id,)).fetchone()

        if not exists:
            raise ValueError("Conversation not found.")

        with connection:

            connection.execute("""
                INSERT INTO conversation_titles
                    (session_id, title)
                VALUES (?, ?)
                ON CONFLICT(session_id)
                DO UPDATE SET title = excluded.title
            """, (session_id, title))


def delete_named_session(session_id, mode="demo"):

    with connect_memory(mode) as connection:

        ensure_titles(connection)

        with connection:

            connection.execute("""
                DELETE FROM conversations
                WHERE session_id = ?
            """, (session_id,))

            connection.execute("""
                DELETE FROM conversation_titles
                WHERE session_id = ?
            """, (session_id,))

