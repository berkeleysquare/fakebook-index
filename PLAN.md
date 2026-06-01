# Fakebook Index — Project Plan

## Problem
Musicians accumulate many "fakebooks" (lead sheet collections). Finding a specific song across many books is tedious. This project builds a searchable master index and eventually serves scanned charts to a phone or tablet.

## Phases

### Phase 1: Index Database (MVP)
Photograph/scan just the index/TOC pages of each book, OCR them, and store in a searchable database.
- **Output:** "Autumn Leaves is in The Real Book Vol. 1, page 42"

### Phase 2: Full Book Scanning
Scan every page, link each chart image to its database record, serve via web app.
- **Output:** Search → tap → see the chart on your tablet

### Phase 3: Key Detection
Use Optical Music Recognition (OMR) to detect key signatures and tag each song.
- **Output:** Search "Autumn Leaves in Bb" and get a transposed or correctly-keyed chart

## Stack Decisions

| Layer | Choice | Rationale |
|---|---|---|
| Image preprocessing | OpenCV (Python) | Deskew, denoise, binarize before OCR |
| OCR | PaddleOCR | Best open-source accuracy on real-world document scans; good two-column layout detection |
| OCR fallback | Google Vision API | For severely degraded pages; ~$1.50/1000 images |
| OMR (key detection) | Audiveris (Java) + oemer (Python) | Audiveris is most mature; oemer easier to integrate |
| Music analysis | music21 (Python) | Analyze MusicXML output from OMR |
| Database | SQLite | Simple, single-file, zero maintenance |
| Backend | FastAPI (Python) | Lightweight, async, easy to add endpoints |
| Frontend | React | User has software background; simple search UI |

## Database Schema (initial)

```sql
CREATE TABLE books (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    short_name TEXT,          -- e.g. "RB1" for Real Book Vol 1
    scan_dir TEXT             -- path to scanned page images
);

CREATE TABLE songs (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    book_id INTEGER REFERENCES books(id),
    page_number INTEGER,
    key_signature TEXT,       -- e.g. "Bb", "F#m" — populated by OMR later
    key_confidence REAL       -- 0.0-1.0, for OMR results
);

CREATE INDEX idx_songs_title ON songs(title);
```

## Pipeline: Scan → OCR → Database

```
Photo/Scan (phone or flatbed)
    → OpenCV: deskew, denoise, binarize, crop margins
    → PaddleOCR: text + layout detection
    → Python parser: extract (title, page_number) pairs from two-column index
    → SQLite ingestion script
    → FastAPI search endpoint
    → React search UI
```

## Directory Layout (planned)

```
fakebook-index/
├── pipeline/
│   ├── preprocess.py       # OpenCV image preprocessing
│   ├── ocr.py              # PaddleOCR wrapper
│   ├── parse_index.py      # Extract (title, page) from OCR output
│   └── ingest.py           # Load parsed data into SQLite
├── api/
│   └── main.py             # FastAPI app
├── frontend/
│   └── ...                 # React search UI
├── data/
│   ├── scans/              # Raw scan images, organized by book
│   └── fakebook.db         # SQLite database
└── PLAN.md
```

## Key Decisions & Notes

- **PaddleOCR over Tesseract:** Tesseract struggles with yellowed pages and curved bindings without heavy preprocessing. PaddleOCR's deep learning model handles real-world degradation better.
- **OMR accuracy expectation:** Key signature detection from real-world fakebook scans is ~70-85% accurate. Build a "confirm/correct key" UI — don't trust OMR results blindly.
- **Copyright:** Keep private. Scanning for personal use is a fair use gray area; do not distribute.
- **Start with index pages only** before committing to full book scanning. The index pipeline proves the approach cheaply.
