import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "rates.db"


def connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS rates (
               date TEXT NOT NULL,          -- YYYY-MM-DD
               session TEXT NOT NULL,       -- AM or PM
               metal TEXT NOT NULL,         -- e.g. gold_999
               price INTEGER NOT NULL,      -- INR per IBJA unit (10 g gold, 1 kg silver), excl. GST
               is_demo INTEGER NOT NULL DEFAULT 0,
               fetched_at TEXT NOT NULL DEFAULT (datetime('now')),
               PRIMARY KEY (date, session, metal)
           )"""
    )
    return conn


def upsert(conn, rows, is_demo=0):
    """rows: iterable of (date, session, metal, price)"""
    conn.executemany(
        """INSERT INTO rates (date, session, metal, price, is_demo) VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(date, session, metal) DO UPDATE SET
             price=excluded.price, is_demo=excluded.is_demo, fetched_at=datetime('now')""",
        [(d, s, m, p, is_demo) for d, s, m, p in rows],
    )
    conn.commit()


def daily_closing(conn):
    """Returns (list of dates ascending, {date: {metal: price}}, {date: session_used}, any_demo).
    Uses the PM rate when present, otherwise AM."""
    data, sessions = {}, {}
    any_demo = False
    for date, session, metal, price, is_demo in conn.execute(
        "SELECT date, session, metal, price, is_demo FROM rates ORDER BY date, session"
    ):
        # AM sorts before PM, so PM overwrites AM
        data.setdefault(date, {})[metal] = price
        sessions[date] = session
        any_demo = any_demo or bool(is_demo)
    return sorted(data), data, sessions, any_demo
