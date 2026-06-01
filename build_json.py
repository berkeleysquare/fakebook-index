#!/usr/bin/env python3
"""
Export SQLite database to JSON files for the React search app.

Usage:
    python build_json.py                  # writes data/books.json + data/songs.json
    python build_json.py --db path/to.db  # custom DB path
    python build_json.py --out public/    # custom output directory
"""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def export(db_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    books = [
        {
            "id":         row["id"],
            "title":      row["title"],
            "short_name": row["short_name"],
            "image":      row["image"],
            "updated_at": row["updated_at"],
        }
        for row in conn.execute("SELECT * FROM books ORDER BY id")
    ]

    songs = [
        {
            "title":     row["title"],
            "page":      row["page_number"],
            "book_id":   row["book_id"],
            "performer": row["performer"] if "performer" in row.keys() else None,
        }
        for row in conn.execute(
            "SELECT title, page_number, book_id, performer FROM songs ORDER BY book_id, page_number"
        )
    ]

    conn.close()

    books_path = out_dir / "books.json"
    songs_path = out_dir / "songs.json"

    books_path.write_text(json.dumps(books, indent=2, ensure_ascii=False))
    songs_path.write_text(json.dumps(songs, ensure_ascii=False))

    print(f"Exported {len(books)} books → {books_path}")
    print(f"Exported {len(songs)} songs → {songs_path}")
    size_kb = songs_path.stat().st_size / 1024
    print(f"songs.json size: {size_kb:.1f} KB")


def main():
    parser = argparse.ArgumentParser(description="Export fakebook DB to JSON")
    parser.add_argument("--db", default=None, help="SQLite DB path")
    parser.add_argument("--out", default=None, help="Output directory (default: data/)")
    args = parser.parse_args()

    root = Path(__file__).parent
    db_path = Path(args.db) if args.db else root / "data" / "fakebook.db"
    out_dir = Path(args.out) if args.out else root / "app" / "public" / "data"

    export(db_path, out_dir)


if __name__ == "__main__":
    main()
