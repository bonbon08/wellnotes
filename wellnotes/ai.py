"""AI study sheets (Lernzettel): a notebook is condensed into Markdown by the Anthropic Messages API.

Text is taken from PDF pages and text boxes.  Handwritten pages (or pages without
any text) are sent as images so the model can read them.  The API key comes from
the ``ANTHROPIC_API_KEY`` environment variable or the system keyring.  Nothing is
sent without the user starting it.
"""

import base64
import json
import os
import urllib.error
import urllib.request

from . import render, settings

SERVICE = "wellnotes"
ACCOUNT = "anthropic-api-key"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
MODEL = "claude-sonnet-5-5"
MAX_PAGES = 60
IMAGE_WIDTH = 1000  # px; handwriting needs more resolution than a thumbnail
MIN_TEXT = 40  # characters of extracted text below which a page counts as "no text"
MAX_TOKENS = 8000

SYSTEM = """Du erstellst aus Notizen einen kompakten Lernzettel auf Deutsch, als Markdown.
- Gliedere den Inhalt nach Themen mit Überschriften (# und ##).
- Schreibe Formeln in LaTeX: im Fließtext $…$, abgesetzt $$…$$. Nur gültiges LaTeX verwenden.
- Hebe Definitionen, Formeln, Einheiten und Merksätze hervor (z. B. mit **fett**).
- Übernimm nur Inhalte aus den Notizen. Ergänze nichts Sachliches, was dort nicht steht.
- Unleserliche Stellen markierst du mit [unleserlich].
- Gib ausschließlich den Markdown-Text aus, ohne Vorrede."""


class AIError(Exception):
    pass


def api_key():
    return os.environ.get("ANTHROPIC_API_KEY") or settings.lookup_secret(SERVICE, ACCOUNT) or ""


def save_api_key(key):
    settings.store_secret(SERVICE, ACCOUNT, key)


def collect(doc, images=True, max_pages=MAX_PAGES):
    """Content blocks for the API: text per page, page images for handwritten or text-less pages.

    Returns ``(blocks, skipped)`` where ``skipped`` counts pages beyond ``max_pages``.
    """
    res = render.ResourceCache(doc)
    blocks = []
    pages = doc.pages[:max_pages]
    for n, page in enumerate(pages, 1):
        text = _page_text(doc, page, res)
        handwritten = any(e.kind == "stroke" for e in page.elements)
        if text.strip():
            blocks.append({"type": "text", "text": "Seite %d:\n%s" % (n, text.strip())})
        if images and (handwritten or len(text.strip()) < MIN_TEXT):
            jpeg = render.thumbnail_jpeg(page, res, width=IMAGE_WIDTH)
            blocks.append({"type": "text", "text": "Seite %d als Bild:" % n})
            blocks.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                       "data": base64.b64encode(jpeg).decode("ascii")}})
    if not blocks:
        raise AIError("Das Notizbuch enthält keine lesbaren Inhalte")
    return blocks, max(0, len(doc.pages) - max_pages)


def _page_text(doc, page, res):
    parts = []
    bg = page.background
    if bg.kind == "pdf" and bg.att:
        pdf = res.pdf(bg.att)
        if pdf and 0 <= bg.index < pdf.get_n_pages():
            parts.append(pdf.get_page(bg.index).get_text() or "")
    for e in page.elements:
        if e.kind == "text" and e.text:
            parts.append(e.text)
    return "\n".join(p for p in parts if p)


def build_request(blocks, title, model=MODEL):
    content = [{"type": "text", "text": "Notizbuch: %s\nErstelle daraus den Lernzettel." % title}] + blocks
    return {"model": model, "max_tokens": MAX_TOKENS, "system": SYSTEM,
            "messages": [{"role": "user", "content": content}]}


def send(payload, key, post=None):
    """POST to the Messages API and return the answer text.  ``post`` replaces the HTTP call in tests."""
    if post is None:
        post = _post
    try:
        data = post(payload, key)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        e.close()
        try:
            detail = json.loads(detail).get("error", {}).get("message", detail)
        except ValueError:
            pass
        raise AIError("API-Fehler %d: %s" % (e.code, detail)) from e
    except urllib.error.URLError as e:
        raise AIError("Keine Verbindung zur API: %s" % e.reason) from e
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
    if not text:
        raise AIError("Die API hat keinen Text geliefert")
    return text


def _post(payload, key):
    req = urllib.request.Request(API_URL, data=json.dumps(payload).encode("utf-8"), method="POST", headers={
        "x-api-key": key, "anthropic-version": API_VERSION, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


def study_sheet(doc, key, images=True, post=None):
    """Markdown study sheet for a notebook.  Raises ``AIError`` with a German message on failure."""
    if not key:
        raise AIError("Kein API-Schlüssel hinterlegt")
    blocks, skipped = collect(doc, images=images)
    md = send(build_request(blocks, doc.title or "Notizbuch"), key, post=post)
    if skipped:
        md += "\n\n*Hinweis: Nur die ersten %d Seiten wurden berücksichtigt.*" % MAX_PAGES
    return md
