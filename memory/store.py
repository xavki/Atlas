"""Persistencia con SQLite: hechos + historial de conversación."""
import sqlite3
import threading
import time
from typing import Iterable

from core.config import settings

_DB_PATH = settings.DATA_DIR / "memory.db"
_LOCK = threading.RLock()


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(_DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _LOCK, _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS facts (
            category   TEXT NOT NULL,
            key        TEXT NOT NULL,
            value      TEXT NOT NULL,
            updated_at REAL NOT NULL,
            PRIMARY KEY (category, key)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            role       TEXT NOT NULL,
            content    TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        """)


# --- Facts -------------------------------------------------------------------

def set_fact(category: str, key: str, value: str) -> None:
    cat = (category or "notes").strip().lower()
    k = (key or "").strip()
    v = (value or "").strip()
    if not k or not v:
        return
    with _LOCK, _conn() as c:
        c.execute(
            "INSERT INTO facts(category,key,value,updated_at) "
            "VALUES(?,?,?,?) "
            "ON CONFLICT(category,key) DO UPDATE SET "
            "  value=excluded.value, updated_at=excluded.updated_at",
            (cat, k, v, time.time()),
        )


def delete_fact(category: str, key: str) -> bool:
    with _LOCK, _conn() as c:
        cur = c.execute(
            "DELETE FROM facts WHERE category=? AND key=?",
            (category.strip().lower(), key.strip()),
        )
        return cur.rowcount > 0


def all_facts() -> list[dict]:
    with _LOCK, _conn() as c:
        rows = c.execute(
            "SELECT category, key, value FROM facts ORDER BY category, key"
        ).fetchall()
    return [dict(r) for r in rows]


def search_facts(query: str) -> list[dict]:
    q = f"%{query.strip().lower()}%"
    with _LOCK, _conn() as c:
        rows = c.execute(
            "SELECT category, key, value FROM facts "
            "WHERE lower(key) LIKE ? OR lower(value) LIKE ? OR lower(category) LIKE ? "
            "ORDER BY category, key",
            (q, q, q),
        ).fetchall()
    return [dict(r) for r in rows]


# --- Messages ----------------------------------------------------------------

def add_message(role: str, content: str) -> None:
    with _LOCK, _conn() as c:
        c.execute(
            "INSERT INTO messages(role, content, created_at) VALUES (?,?,?)",
            (role, content, time.time()),
        )


def recent_messages(limit: int = 20) -> list[dict]:
    with _LOCK, _conn() as c:
        rows = c.execute(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


# --- Formatting for prompt ---------------------------------------------------

def format_facts_for_prompt() -> str:
    rows = all_facts()
    if not rows:
        return ""
    by_cat: dict[str, list[tuple[str, str]]] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append((r["key"], r["value"]))
    parts = []
    for cat, kvs in by_cat.items():
        parts.append(f"### {cat}")
        for k, v in kvs:
            parts.append(f"- {k}: {v}")
    return "\n".join(parts)


init_db()
