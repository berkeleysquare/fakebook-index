"""
Vision-LLM-based index extractor.

Sends a raw image to a vision model (Claude or Ollama) and gets back
(title, page_number) pairs as structured JSON — no OCR + regex pipeline needed.

Usage:
    from vision_ocr import extract_entries
    entries = extract_entries("images/just_standards001.jpg")
    entries = extract_entries("images/page.jpg", backend="ollama", model="llava")
"""
import base64
import json
import re
from pathlib import Path

from parse_index import IndexEntry

# ── Shared prompt ────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """\
You are an expert at reading music fakebook index pages.

Your job: extract every song entry from the index image and return them as JSON.

An index page lists songs with their page numbers. Two common layouts:
  Title-first:  SONG TITLE ............. 42
  Number-first: 42  Song Title — Performer Name

Rules:
- Extract ALL visible entries, even if the text looks garbled.
- Return ONLY a JSON array. No markdown, no explanation.
- Each element: {"title": "...", "page": 42, "performer": "...or null"}
- Title: use Title Case. Preserve contractions (Ain't, Won't, etc.).
- Performer: include only if clearly shown (usually after an em-dash or en-dash).
- Page: integer only. If a number is ambiguous, make your best guess.
- Skip headers, footers, and decorative text that are not song entries.

Example output:
[
  {"title": "Ain't Misbehavin'", "page": 14, "performer": null},
  {"title": "All The Things You Are", "page": 15, "performer": null},
  {"title": "A Felicidade", "page": 31, "performer": "Antonio Carlos Jobim"}
]"""


def _load_image_b64(path: str) -> tuple[str, str]:
    """Return (base64_data, media_type) for a JPEG or PNG image."""
    p = Path(path)
    suffix = p.suffix.lower()
    media_type = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
    with open(p, "rb") as f:
        return base64.standard_b64encode(f.read()).decode(), media_type


def _parse_response(text: str, debug: bool = False) -> list[IndexEntry]:
    """Extract JSON array from model response and convert to IndexEntry list."""
    # Strip markdown code fences if present
    text = re.sub(r"```(?:json)?\s*", "", text).strip()
    if debug:
        print(f"\n[vision debug] raw response ({len(text)} chars):\n{text[:500]}")

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to find a JSON array anywhere in the response
        m = re.search(r'\[.*\]', text, re.DOTALL)
        if not m:
            return []
        try:
            data = json.loads(m.group())
        except json.JSONDecodeError:
            return []

    # Normalise: unwrap {"songs": [...]} envelope, or promote bare single entry
    if isinstance(data, dict):
        for key in ("songs", "entries", "results", "index"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            # Bare single-entry dict — treat as a one-element list
            if "title" in data and "page" in data:
                data = [data]
            else:
                return []

    entries = []
    for item in data:
        try:
            if not isinstance(item, dict):
                continue
            page = int(item.get("page", 0))
            title = str(item.get("title", "")).strip()
            performer = item.get("performer") or None
            if performer:
                performer = str(performer).strip() or None
            if title and 1 <= page <= 999:
                entries.append(IndexEntry(title=title, page_number=page, performer=performer))
        except (ValueError, TypeError):
            continue
    return entries


# ── Claude backend ────────────────────────────────────────────────────────────

def _extract_claude(image_path: str, model: str) -> list[IndexEntry]:
    import anthropic

    client = anthropic.Anthropic()
    b64, media_type = _load_image_b64(image_path)

    try:
        response = client.messages.create(
            model=model,
            max_tokens=4096,
            system=[
                {
                    "type": "text",
                    "text": _SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": "Extract all song entries from this index page.",
                        },
                    ],
                }
            ],
        )
    except anthropic.BadRequestError as e:
        print(f"\n  [vision] API refused {Path(image_path).name}: {e} — skipping", flush=True)
        return []

    return _parse_response(response.content[0].text)


# ── Ollama backend ────────────────────────────────────────────────────────────

def _extract_ollama(image_path: str, model: str, base_url: str,
                    debug: bool = False) -> list[IndexEntry]:
    import urllib.request

    b64, _ = _load_image_b64(image_path)

    payload = json.dumps({
        "model": model,
        "prompt": f"{_SYSTEM_PROMPT}\n\nExtract ALL song entries from this index page. Return only the JSON array, nothing else.",
        "images": [b64],
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read())

    return _parse_response(result.get("response", ""), debug=debug)


# ── Public API ────────────────────────────────────────────────────────────────

def extract_entries(
    image_path: str,
    backend: str = "claude",
    model: str | None = None,
    ollama_url: str = "http://localhost:11434",
    debug: bool = False,
) -> list[IndexEntry]:
    """
    Extract index entries from an image using a vision LLM.

    backend: 'claude' (default) or 'ollama'
    model:   Claude model ID or Ollama model name. Defaults:
               claude → 'claude-haiku-4-5'
               ollama → 'llava'
    debug:   Print raw model response for troubleshooting.
    """
    if backend == "claude":
        return _extract_claude(image_path, model or "claude-haiku-4-5")
    elif backend == "ollama":
        return _extract_ollama(image_path, model or "llava", ollama_url, debug=debug)
    else:
        raise ValueError(f"Unknown backend {backend!r}. Use 'claude' or 'ollama'.")
