"""Local handwriting recognition with the ``tesseract`` command.

Runs entirely on this machine; nothing is sent anywhere.  Results are cached
per page under ``$XDG_CACHE_HOME/wellnotes/ocr`` and keyed by the page's
strokes, so a page is only recognised again after its handwriting changed.

The cache is read by the MCP server too, which is why this module does not
import GTK.  Only ``schedule()`` needs the render module and runs in a thread.
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

DEFAULT_LANG = "deu+eng"
_lock = threading.Lock()


def available():
    return shutil.which("tesseract") is not None


def _cache_root():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "wellnotes", "ocr")


def _safe(name):
    return bool(name) and all(c.isalnum() or c == "-" for c in name)


def _cache_file(doc_id, page_id):
    if not (_safe(doc_id) and _safe(page_id)):
        return None
    return os.path.join(_cache_root(), doc_id, page_id + ".json")


def stroke_key(width, height, strokes, lang):
    """Hash of everything that influences the recognised text (page size, strokes, language)."""
    blob = json.dumps({"w": width, "h": height, "lang": lang, "strokes": strokes},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(blob.encode()).hexdigest()


def key_for_page_json(page, lang):
    """Key computed from a page as stored in wellnotes.json (same result as in the app)."""
    strokes = [e for e in page.get("elements", []) if e.get("kind") == "stroke"]
    return stroke_key(page.get("width"), page.get("height"), strokes, lang)


def load_text(doc_id, page_id, key):
    """Cached text for a page, or None if missing or stale."""
    path = _cache_file(doc_id, page_id)
    if path is None:
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    return data.get("text") if data.get("key") == key else None


def _store(doc_id, page_id, key, text):
    path = _cache_file(doc_id, page_id)
    if path is None:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"key": key, "text": text}, f, ensure_ascii=False)
    os.replace(tmp, path)


def recognize_png(png, lang=DEFAULT_LANG):
    """Run tesseract on PNG bytes and return the recognised text."""
    exe = shutil.which("tesseract")
    if exe is None:
        raise RuntimeError("tesseract ist nicht installiert")
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        tmp.write(png)
        tmp.flush()
        proc = subprocess.run([exe, tmp.name, "stdout", "-l", lang], capture_output=True, text=True, timeout=300, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "tesseract fehlgeschlagen")
    return proc.stdout.strip()


def _stroke_png(page):
    """Render only the handwriting of a page on white paper (no typed text, no background lines)."""
    from . import render
    from .model import Background, Page

    blank = Page(page.width, page.height, Background("blank", (1, 1, 1)),
                 [e for e in page.elements if e.kind == "stroke"])
    surf = render.page_surface(blank, None, 2.0)
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


def schedule(doc, lang=DEFAULT_LANG):
    """Recognise the handwriting of all pages of ``doc`` that changed since the last run.

    ``doc`` must be a snapshot that nobody else mutates.  Runs in a background thread.
    """
    if not available() or not _safe(doc.id):
        return
    threading.Thread(target=_run, args=(doc, lang), daemon=True).start()


def _run(doc, lang):
    if not _lock.acquire(blocking=False):
        return  # another notebook is being recognised; the next save picks this one up
    try:
        for page in doc.pages:
            strokes = [e.to_json() for e in page.elements if e.kind == "stroke"]
            if not strokes or not _safe(page.id):
                continue
            key = stroke_key(page.width, page.height, strokes, lang)
            if load_text(doc.id, page.id, key) is not None:
                continue
            try:
                text = recognize_png(_stroke_png(page), lang)
            except Exception as e:  # keep going with the other pages
                print("wellnotes: OCR fehlgeschlagen (Seite %s): %s" % (page.id, e), file=sys.stderr)
                continue
            _store(doc.id, page.id, key, text)
    finally:
        _lock.release()
