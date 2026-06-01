import re
from typing import NamedTuple


class IndexEntry(NamedTuple):
    title: str
    page_number: int
    performer: str | None = None


def _title_case(s: str) -> str:
    """Title-case without capitalizing the letter after an apostrophe (ain't → Ain't)."""
    titled = s.title()
    return re.sub(r"([A-Za-z])'([A-Z])", lambda m: m.group(1) + "'" + m.group(2).lower(), titled)


# ── Format auto-detection ────────────────────────────────────────────────────

def _detect_format(lines: list[dict]) -> str:
    """
    Sample the first 40 non-empty lines and count characteristic patterns.

    Title-first  ("AFTER YOU ......... 10")  → title, then dots/spaces, then number
    Number-first ("31 A Felicidade — Jobim") → leading number, then title
    """
    title_first = 0
    number_first = 0
    for line in lines[:40]:
        text = line['text'].strip()
        if not text:
            continue
        if re.match(r'^\d{1,3}\s+\S', text):
            number_first += 1
        elif re.search(r'[.\-_·]{2,}\s*\d{1,3}\s*$', text) or re.search(r'\s{2,}\d{1,3}\s*$', text):
            title_first += 1

    return 'title_first' if title_first >= number_first else 'number_first'


# ── Title-first parser  ("Just Standards" style) ─────────────────────────────
# Examples:
#   AFTER YOU ........................ 10
#   ALL OR NOTHING AT ALL ........... 11
#   BODY AND SOUL ................... 59
#
# OCR often splits each line into a title fragment and a separate page-number
# fragment (the dot-leader confuses detection boundaries). We handle both:
#   Pass 1 – full-line regex for entries captured as a single OCR hit.
#   Pass 2 – row-band grouping: match each title fragment to the nearest
#             page-number fragment that appears to its right on the same row.

_DOTTED_RE = re.compile(r'^([A-Za-z\(\'\"].+?)\s*[.\-_·]{2,}\s*(\d{1,3})\s*$')
_SPACED_RE  = re.compile(r'^([A-Za-z\(\'\"].+?)\s{3,}(\d{1,3})\s*$')
_PAGE_FRAG  = re.compile(r'^[.·:,;|!]{0,8}(\d{1,3})[.·:,;|!]{0,2}$')
_TITLE_FRAG = re.compile(r'^[A-Za-z(\'\"]')

# Maximum horizontal distance (px) between a title and its page number.
# Prevents a left-column title from grabbing the right column's page number.
_MAX_COL_GAP = 1200


def _parse_title_first(lines: list[dict]) -> list[IndexEntry]:
    entries = []
    matched = set()

    # Pass 1: single-fragment entries (title + dots + page in one OCR hit)
    for i, line in enumerate(lines):
        text = line['text'].strip()
        m = _DOTTED_RE.match(text) or _SPACED_RE.match(text)
        if m:
            title = _title_case(m.group(1).rstrip('.· '))
            page = int(m.group(2))
            if 1 <= page <= 999:
                entries.append(IndexEntry(title=title, page_number=page))
                matched.add(i)

    # Pass 2: row-band grouping for split fragments
    bands: dict[int, list[dict]] = {}
    for i, line in enumerate(lines):
        if i not in matched:
            key = round(line['top_y'] / 20) * 20
            bands.setdefault(key, []).append(line)

    for _, frags in sorted(bands.items()):
        frags.sort(key=lambda f: f['left_x'])
        titles = []
        pages  = []
        for f in frags:
            raw = f['text'].strip()
            clean = raw.rstrip('.·: ')
            pm = _PAGE_FRAG.match(raw)
            if pm:
                n = int(pm.group(1))
                if n >= 5:          # skip single-digit noise fragments
                    pages.append((f['left_x'], n))
            elif _TITLE_FRAG.match(raw) and len(clean) > 3:
                titles.append((f['left_x'], clean))

        for t_x, title in titles:
            right = [(px, pg) for px, pg in pages
                     if t_x < px <= t_x + _MAX_COL_GAP]
            if right:
                _, page = min(right, key=lambda p: p[0])
                if 1 <= page <= 999:
                    entries.append(IndexEntry(title=_title_case(title), page_number=page))

    return entries


# ── Number-first parser  ("Ultimate Jazz Fakebook" style) ────────────────────
# Examples:
#   31 A Felicidade — Antonio Carlos Jobim
#   59 Bill Bailey — Louis Armstrong
#   85 Christmas Song, The (Chestnuts ...) — Mel Tormé / Nat King Cole
# Section headers ("A", "B", …) are skipped.

# Separator: em-dash, en-dash, or isolated " - " (space-dash-space).
# Bare hyphen is intentionally excluded to avoid splitting hyphenated titles
# like "Ah-Leu-Cha" or "AC-DC Current".
_NUM_TITLE_RE = re.compile(r'^(\d{1,3})\s+(.+?)(?:(?:\s*[—–]\s*|\s-\s)(.+))?$')


def _parse_number_first(lines: list[dict]) -> list[IndexEntry]:
    entries = []
    for line in lines:
        text = line['text'].strip()
        if re.fullmatch(r'[A-Z]', text):   # single-letter section header
            continue
        m = _NUM_TITLE_RE.match(text)
        if m:
            page = int(m.group(1))
            title = _title_case(m.group(2).strip())
            performer = m.group(3).strip() if m.group(3) else None
            if 1 <= page <= 999:
                entries.append(IndexEntry(title=title, page_number=page, performer=performer))
    return entries


# ── Public API ────────────────────────────────────────────────────────────────

def parse_index(ocr_lines: list[dict],
                format_hint: str | None = None) -> list[IndexEntry]:
    """
    Parse OCR output into IndexEntry list.

    format_hint: 'title_first' | 'number_first' | None (auto-detect).
    """
    fmt = format_hint or _detect_format(ocr_lines)
    if fmt == 'title_first':
        return _parse_title_first(ocr_lines)
    return _parse_number_first(ocr_lines)
