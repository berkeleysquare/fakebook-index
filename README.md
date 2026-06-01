# Fakebook Index

A searchable master index across multiple jazz and standards fakebooks (lead sheet collections). Scan the index pages once, search everywhere.

## Demo

[fakebooker.jkboxed.com](https://fakebooker.jkboxed.com/)

## How it works

```
images/*.jpg  →  pipeline  →  data/fakebook.db  →  build_json.py  →  React app
```

1. **Pipeline** — OCR or vision LLM reads index/TOC page scans and writes song entries to SQLite
2. **Export** — `build_json.py` dumps the DB to static JSON files
3. **App** — a Vite/React SPA reads the JSON and serves instant in-browser search with per-book filtering

## Setup

**Python pipeline**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

PaddleOCR models are downloaded automatically on first run to `~/.paddlex/official_models/`.

For the default vision backend, set your Anthropic API key:

```bash
export ANTHROPIC_API_KEY=sk-...
```

**React app**

```bash
cd app
npm install
npm run dev
```

## Adding a book

### 1. Scan the index pages

Photograph or scan the table of contents / index pages and save them as JPGs, e.g. `images/real_book_one001.jpg`, `images/real_book_one002.jpg`, …

### 2. Run the pipeline

```bash
# Default: vision LLM (claude-haiku) — most accurate
python run_pipeline.py --book "The Real Book" --short-name RB1 images/real_book_one*.jpg

# Ollama (fully local, no API key)
python run_pipeline.py --book "The Real Book" --short-name RB1 \
    --backend ollama --model llava images/real_book_one*.jpg

# Offline OCR + regex fallback
python run_pipeline.py --book "The Real Book" --short-name RB1 \
    --ocr-only images/real_book_one*.jpg
```

Useful flags:

| Flag | Description |
|---|---|
| `--performer "Frank Sinatra"` | Default performer for every entry (for single-artist books) |
| `--format title_first \| number_first` | Override index format auto-detection |
| `--preprocess` | Apply OpenCV deskew/denoise before OCR (for `--ocr-only`) |
| `--verbose` | Print every parsed entry |
| `--db path/to.db` | Use a custom database path |

### 3. Add a cover image

Drop a cover thumbnail into `cover_images/` named to match the short name (e.g. `cover_images/RB1.jpg`), then register it in the database:

```bash
sqlite3 data/fakebook.db \
  "UPDATE books SET image='RB1.jpg' WHERE short_name='RB1';"
```

### 4. Export to JSON

```bash
python build_json.py
```

This writes `app/public/data/books.json` and `app/public/data/songs.json`.

### 5. Rebuild the app

```bash
cd app && npm run build
```

## Project structure

```
run_pipeline.py       # pipeline entry point
build_json.py         # DB → JSON export
requirements.txt

pipeline/
  preprocess.py       # OpenCV deskew / denoise / binarize
  ocr.py              # PaddleOCR wrapper
  parse_index.py      # regex parser, two index formats
  vision_ocr.py       # Claude / Ollama vision backend
  ingest.py           # SQLite schema and upsert logic

data/
  fakebook.db         # SQLite (gitignored, generated)
  books.json          # exported (gitignored, generated)
  songs.json          # exported (gitignored, generated)

images/               # raw index scans (gitignored)
cover_images/         # book cover thumbnails (gitignored)

app/                  # Vite + React search UI
  src/
    components/
      SearchBar.jsx
      BookFilter.jsx
      SongList.jsx
    services/
      fakebookService.js
  public/data/        # served JSON (gitignored, populated by build_json.py)
```

## Index format notes

The parser handles two common index layouts automatically:

- **Title-first** (e.g. *Just Standards*): `SONG TITLE ........ PAGE`
- **Number-first** (e.g. *Ultimate Jazz Fakebook*): `PAGE  Song Title — Performer(s)`

Use `--format` to override if auto-detection gets it wrong.

## Roadmap

- **Phase 1** *(current)* — OCR index/TOC pages → searchable song list
- **Phase 2** — Full page scanning → link to individual song sheets
- **Phase 3** — OMR (optical music recognition) → key/chord detection
