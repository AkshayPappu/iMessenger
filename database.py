import sqlite3
import threading
from datetime import datetime, timezone

import config

_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    if not hasattr(_local, "conn"):
        _local.conn = sqlite3.connect(config.DATABASE_PATH)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
    return _local.conn


def init_db() -> None:
    conn = _get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            sender          TEXT    NOT NULL,
            chat_guid       TEXT    NOT NULL,
            body            TEXT    NOT NULL,
            relevance_score INTEGER NOT NULL DEFAULT 0,
            ai_reply        TEXT,
            replied         INTEGER NOT NULL DEFAULT 0,
            created_at      TEXT    NOT NULL
        )
        """
    )
    conn.commit()


def save_message(
    sender: str,
    chat_guid: str,
    body: str,
    relevance_score: int,
    ai_reply: str | None,
    replied: bool,
) -> dict:
    conn = _get_conn()
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        """
        INSERT INTO messages (sender, chat_guid, body, relevance_score, ai_reply, replied, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (sender, chat_guid, body, relevance_score, ai_reply, int(replied), now),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM messages WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def get_messages(limit: int = 50, offset: int = 0) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM messages ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    return [dict(r) for r in rows]


def get_stats() -> dict:
    conn = _get_conn()
    row = conn.execute(
        """
        SELECT
            COUNT(*)                          AS total,
            COALESCE(SUM(replied), 0)         AS replied,
            COALESCE(AVG(relevance_score), 0) AS avg_relevance
        FROM messages
        """
    ).fetchone()
    return dict(row)
