"""Tiny SQLite data layer for checkmyping (Part 1).

We use plain sqlite3 from the standard library so there's nothing extra to
install and it's easy to follow on camera. In Part 3 we swap this file's
internals for Supabase (Postgres) without changing the rest of the app.
"""
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "checkmyping.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us do row["column"]
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS targets (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                label           TEXT NOT NULL,
                address         TEXT NOT NULL,
                kind            TEXT NOT NULL,      -- 'http' or 'tcp'
                last_ok         INTEGER,            -- 1 up, 0 down, NULL never checked
                last_latency_ms REAL,
                last_status     TEXT,
                last_checked    TEXT
            )
            """
        )
        conn.commit()


def add_target(label: str, address: str, kind: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO targets (label, address, kind) VALUES (?, ?, ?)",
            (label, address, kind),
        )
        conn.commit()
        return cur.lastrowid


def list_targets():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM targets ORDER BY id").fetchall()


def get_target(target_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM targets WHERE id = ?", (target_id,)
        ).fetchone()


def delete_target(target_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM targets WHERE id = ?", (target_id,))
        conn.commit()


def save_result(target_id: int, ok: bool, latency_ms, status: str):
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE targets
               SET last_ok = ?, last_latency_ms = ?, last_status = ?, last_checked = ?
             WHERE id = ?
            """,
            (
                1 if ok else 0,
                latency_ms,
                status,
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                target_id,
            ),
        )
        conn.commit()
