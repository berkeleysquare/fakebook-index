#!/usr/bin/env python3
"""
Fakebook index ingestion pipeline.

Default (vision): sends each image to a vision LLM (claude-haiku-4-5).
Requires ANTHROPIC_API_KEY in environment, or use --backend ollama.

Usage:
    python run_pipeline.py --book "Just Standards" --short-name JS images/just_standards*.jpg
    python run_pipeline.py --book "Ultimate Jazz Fakebook" --short-name UJF images/ultimate_jazz_fakebook*.jpg

    # Ollama backend (fully local, no API key needed):
    python run_pipeline.py --book "..." --backend ollama --model llava images/*.jpg

    # Fall back to local OCR+regex (offline, no API key):
    python run_pipeline.py --book "..." --ocr-only images/*.jpg
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'pipeline'))

from preprocess import preprocess
from ocr import run_ocr
from parse_index import parse_index, IndexEntry
from ingest import init_db, upsert_book, ingest_entries

# Minimum entries from OCR path before auto-falling-back to vision
_VISION_FALLBACK_THRESHOLD = 5


def process_image_ocr(path: str, format_hint: str | None,
                      do_preprocess: bool) -> list:
    ocr_input = preprocess(path) if do_preprocess else path
    lines = run_ocr(ocr_input)
    return parse_index(lines, format_hint=format_hint)


def process_image_vision(path: str, backend: str, model: str | None,
                         ollama_url: str) -> list:
    from vision_ocr import extract_entries
    return extract_entries(path, backend=backend, model=model,
                           ollama_url=ollama_url)


def process_image(path: str, format_hint: str | None, verbose: bool,
                  do_preprocess: bool, ocr_only: bool, backend: str,
                  model: str | None, ollama_url: str,
                  default_performer: str | None = None) -> list:
    from parse_index import IndexEntry
    print(f"  {Path(path).name}", end=' ... ', flush=True)

    if ocr_only:
        entries = process_image_ocr(path, format_hint, do_preprocess)
    else:
        entries = process_image_vision(path, backend, model, ollama_url)

    if default_performer:
        entries = [
            e if e.performer else IndexEntry(e.title, e.page_number, default_performer)
            for e in entries
        ]


    print(f"{len(entries)} entries")
    if verbose:
        for e in entries:
            performer = f"  [{e.performer}]" if e.performer else ""
            print(f"    p{e.page_number:>3}  {e.title}{performer}")
    return entries


def main():
    parser = argparse.ArgumentParser(description="Ingest a fakebook index into SQLite")
    parser.add_argument('images', nargs='+', help="Index scan image(s)")
    parser.add_argument('--book', required=True, help="Full book title")
    parser.add_argument('--short-name', dest='short_name',
                        help="Short identifier, e.g. RB1")
    parser.add_argument('--db', default=None,
                        help="SQLite database path (default: data/fakebook.db)")
    parser.add_argument('--ocr-only', action='store_true',
                        help="Use local OCR+regex instead of vision LLM (offline, no API key)")
    parser.add_argument('--preprocess', action='store_true',
                        help="Apply OpenCV deskew/denoise/binarize (--ocr-only only)")
    parser.add_argument('--format', dest='format_hint',
                        choices=['title_first', 'number_first'],
                        help="Override format auto-detection (--ocr-only only)")
    parser.add_argument('--backend', default='claude',
                        choices=['claude', 'ollama'],
                        help="Vision backend (default: claude)")
    parser.add_argument('--model', default=None,
                        help="Model override (default: claude-haiku-4-5 / llava)")
    parser.add_argument('--ollama-url', default='http://localhost:11434',
                        help="Ollama base URL (default: http://localhost:11434)")
    parser.add_argument('--performer', default=None,
                        help="Default performer for all entries (e.g. 'Frank Sinatra')")
    parser.add_argument('--verbose', '-v', action='store_true')
    args = parser.parse_args()

    db_path = args.db or Path(__file__).parent / 'data' / 'fakebook.db'
    conn = init_db(db_path)
    book_id = upsert_book(conn, args.book, short_name=args.short_name)
    print(f"Book: {args.book!r}  (id={book_id}, db={db_path})")

    all_entries = []
    for path in args.images:
        all_entries.extend(process_image(
            path,
            format_hint=args.format_hint,
            verbose=args.verbose,
            do_preprocess=args.preprocess,
            ocr_only=args.ocr_only,
            backend=args.backend,
            model=args.model,
            ollama_url=args.ollama_url,
            default_performer=args.performer,
        ))

    ingest_entries(conn, book_id, all_entries)
    print(f"\nDone — {len(all_entries)} songs ingested for {args.book!r}.")


if __name__ == '__main__':
    main()
