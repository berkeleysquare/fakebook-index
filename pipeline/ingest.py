import sqlite3
from pathlib import Path

from parse_index import IndexEntry

DB_PATH = Path(__file__).parent.parent / 'data' / 'fakebook.db'

_SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    short_name TEXT,
    scan_dir   TEXT,
    image      TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS songs (
    id             INTEGER PRIMARY KEY,
    title          TEXT NOT NULL,
    book_id        INTEGER REFERENCES books(id),
    page_number    INTEGER,
    performer      TEXT,
    key_signature  TEXT,
    key_confidence REAL
);

CREATE INDEX IF NOT EXISTS idx_songs_title ON songs(title);
"""


def init_db(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(_SCHEMA)
    conn.commit()
    return conn


def upsert_book(conn: sqlite3.Connection, title: str,
                short_name: str | None = None,
                scan_dir: str | None = None) -> int:
    row = conn.execute("SELECT id FROM books WHERE title = ?", (title,)).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO books (title, short_name, scan_dir) VALUES (?, ?, ?)",
        (title, short_name, scan_dir),
    )
    conn.commit()
    return cur.lastrowid


def ingest_entries(conn: sqlite3.Connection, book_id: int,
                   entries: list[IndexEntry]) -> int:
    conn.executemany(
        "INSERT INTO songs (title, book_id, page_number, performer) VALUES (?, ?, ?, ?)",
        [(e.title, book_id, e.page_number, e.performer) for e in entries],
    )
    conn.commit()
    return len(entries)
