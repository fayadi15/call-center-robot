"""
SQLite Database operations for AI Ticket Bot
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from .models import Ticket, TicketCreate, ChatMessage, ConversationHistory


# Database path
DB_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DB_DIR / "tickets.db"


def ensure_db_directory():
    """Ensure the data directory exists"""
    DB_DIR.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    """Context manager for database connections"""
    ensure_db_directory()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_database():
    """Initialize database with required tables"""
    ensure_db_directory()
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Create tickets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                channel TEXT DEFAULT 'chat',
                category TEXT NOT NULL,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT DEFAULT 'MEDIUM',
                sentiment TEXT DEFAULT 'NEUTRAL',
                status TEXT DEFAULT 'open',
                session_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP
            )
        """)
        
        # Create conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                messages TEXT DEFAULT '[]',
                extracted_info TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create logs table for traceability
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                event_type TEXT NOT NULL,
                event_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print(f"✅ Database initialized at {DB_PATH}")


# ---------- Ticket Operations ----------

def create_ticket(ticket_data: TicketCreate, session_id: Optional[str] = None) -> Ticket:
    """Create a new ticket in the database"""
    with get_connection() as conn:
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO tickets (client_name, channel, category, subject, description, 
                                priority, sentiment, session_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticket_data.client_name,
            ticket_data.channel,
            ticket_data.category.value if hasattr(ticket_data.category, 'value') else ticket_data.category,
            ticket_data.subject,
            ticket_data.description,
            ticket_data.priority.value if hasattr(ticket_data.priority, 'value') else ticket_data.priority,
            ticket_data.sentiment.value if hasattr(ticket_data.sentiment, 'value') else ticket_data.sentiment,
            session_id,
            now
        ))
        
        conn.commit()
        ticket_id = cursor.lastrowid
        
        # Log ticket creation
        log_event(session_id, "ticket_created", {"ticket_id": ticket_id})
        
        return get_ticket_by_id(ticket_id)


def get_ticket_by_id(ticket_id: int) -> Optional[Ticket]:
    """Get a ticket by its ID"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        row = cursor.fetchone()
        
        if row:
            return _row_to_ticket(row)
        return None


def get_all_tickets(page: int = 1, per_page: int = 20) -> tuple[List[Ticket], int]:
    """Get all tickets with pagination"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Get total count
        cursor.execute("SELECT COUNT(*) FROM tickets")
        total = cursor.fetchone()[0]
        
        # Get paginated results
        offset = (page - 1) * per_page
        cursor.execute("""
            SELECT * FROM tickets 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """, (per_page, offset))
        
        rows = cursor.fetchall()
        tickets = [_row_to_ticket(row) for row in rows]
        
        return tickets, total


def update_ticket_status(ticket_id: int, status: str) -> Optional[Ticket]:
    """Update ticket status"""
    with get_connection() as conn:
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?
        """, (status, now, ticket_id))
        
        conn.commit()
        return get_ticket_by_id(ticket_id)


def _row_to_ticket(row: sqlite3.Row) -> Ticket:
    """Convert a database row to a Ticket model"""
    return Ticket(
        id=row["id"],
        client_name=row["client_name"],
        channel=row["channel"],
        category=row["category"],
        subject=row["subject"],
        description=row["description"],
        priority=row["priority"],
        sentiment=row["sentiment"],
        status=row["status"],
        session_id=row["session_id"],
        created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else datetime.now(),
        updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None
    )


# ---------- Conversation Operations ----------

def save_conversation(session_id: str, messages: List[ChatMessage], extracted_info: dict):
    """Save or update conversation history"""
    with get_connection() as conn:
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        
        messages_json = json.dumps([
            {"role": m.role, "content": m.content, "timestamp": m.timestamp.isoformat()}
            for m in messages
        ])
        extracted_json = json.dumps(extracted_info)
        
        cursor.execute("""
            INSERT INTO conversations (session_id, messages, extracted_info, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                messages = excluded.messages,
                extracted_info = excluded.extracted_info,
                updated_at = excluded.updated_at
        """, (session_id, messages_json, extracted_json, now, now))
        
        conn.commit()


def get_conversation(session_id: str) -> Optional[ConversationHistory]:
    """Get conversation history by session ID"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM conversations WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        
        if row:
            messages_data = json.loads(row["messages"])
            messages = [
                ChatMessage(
                    role=m["role"],
                    content=m["content"],
                    timestamp=datetime.fromisoformat(m["timestamp"])
                )
                for m in messages_data
            ]
            
            return ConversationHistory(
                session_id=row["session_id"],
                messages=messages,
                extracted_info=json.loads(row["extracted_info"]),
                created_at=datetime.fromisoformat(row["created_at"])
            )
        return None


def delete_conversation(session_id: str):
    """Delete a conversation by session ID"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        conn.commit()


# ---------- Logging Operations ----------

def log_event(session_id: Optional[str], event_type: str, event_data: Dict[str, Any]):
    """Log an event for traceability"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO logs (session_id, event_type, event_data)
            VALUES (?, ?, ?)
        """, (session_id, event_type, json.dumps(event_data)))
        conn.commit()


def get_logs(session_id: Optional[str] = None, limit: int = 100) -> List[dict]:
    """Get logs, optionally filtered by session_id"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        if session_id:
            cursor.execute("""
                SELECT * FROM logs WHERE session_id = ? 
                ORDER BY created_at DESC LIMIT ?
            """, (session_id, limit))
        else:
            cursor.execute("""
                SELECT * FROM logs ORDER BY created_at DESC LIMIT ?
            """, (limit,))
        
        rows = cursor.fetchall()
        return [
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "event_type": row["event_type"],
                "event_data": json.loads(row["event_data"]) if row["event_data"] else {},
                "created_at": row["created_at"]
            }
            for row in rows
        ]


# ---------- Export Operations ----------

def export_tickets_csv() -> str:
    """Export all tickets as CSV string"""
    tickets, _ = get_all_tickets(page=1, per_page=10000)
    
    if not tickets:
        return "id,client_name,channel,category,subject,description,priority,sentiment,status,created_at\n"
    
    lines = ["id,client_name,channel,category,subject,description,priority,sentiment,status,created_at"]
    
    for t in tickets:
        # Escape quotes in text fields
        description = t.description.replace('"', '""')
        subject = t.subject.replace('"', '""')
        client_name = t.client_name.replace('"', '""')
        
        lines.append(
            f'{t.id},"{client_name}",{t.channel},{t.category},"{subject}","{description}",'
            f'{t.priority},{t.sentiment},{t.status},{t.created_at.isoformat()}'
        )
    
    return "\n".join(lines)
