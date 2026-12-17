"""AI study sheets (Lernzettel): a notebook is condensed into Markdown by a language model.

Three providers are supported:

- ``anthropic``: the Anthropic Messages API (Claude), needs an API key.
- ``openai``: any OpenAI-compatible Chat Completions endpoint (OpenAI, Mistral, LM Studio,
  llama.cpp server, …), needs a base URL and usually a key.
- ``ollama``: a local Ollama server (OpenAI-compatible endpoint), no key needed.

Text is taken from PDF pages and text boxes.  Handwritten pages (or pages without any
text) are sent as images so the model can read them.  Nothing is sent unless the user
starts it.
"""

import base64
import json
import os
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass

from . import render, settings

SERVICE = "wellnotes"
MODEL = "claude-sonnet-5-5"  # kept for compatibility; the active model comes from Config
MAX_PAGES = 60
IMAGE_WIDTH = 1000  # px; handwriting needs more resolution than a thumbnail
MIN_TEXT = 40  # characters of extracted text below which a page counts as "no text"
MAX_TOKENS = 8000
TIMEOUT = 300

PROVIDERS = {
    "anthropic": {"label": "Anthropic (Claude)", "kind": "anthropic", "url": "https://api.anthropic.com",
                  "model": "claude-sonnet-5-5", "key": True, "env": "ANTHROPIC_API_KEY"},
    "openai": {"label": "OpenAI-kompatibel", "kind": "openai", "url": "https://api.openai.com/v1",
               "model": "gpt-4o", "key": True, "env": "OPENAI_API_KEY"},
    "ollama": {"label": "Ollama (lokal)", "kind": "openai", "url": "http://localhost:11434/v1",
               "model": "llama3.2-vision", "key": False, "env": None},
}

SYSTEM = """Du erstellst aus Notizen einen kompakten Lernzettel auf Deutsch, als Markdown.
- Gliedere den Inhalt nach Themen mit Überschriften (# und ##).
- Schreibe Formeln in LaTeX: im Fließtext $…$, abgesetzt $$…$$. Nur gültiges LaTeX verwenden.
- Hebe Definitionen, Formeln, Einheiten und Merksätze hervor (z. B. mit **fett**).
- Übernimm nur Inhalte aus den Notizen. Ergänze nichts Sachliches, was dort nicht steht.
- Unleserliche Stellen markierst du mit [unleserlich].
- Gib ausschließlich den Markdown-Text aus, ohne Vorrede."""


class AIError(Exception):
    pass


@dataclass
class Config:
    provider: str = "anthropic"
    base_url: str = ""
    model: str = ""
    images: bool = True

    def resolved(self):
        """Provider defaults for every field the user left empty."""
        p = PROVIDERS.get(self.provider, PROVIDERS["anthropic"])
        return {"kind": p["kind"], "url": (self.base_url or p["url"]).rstrip("/"),
                "model": self.model or p["model"], "key": p["key"]}


def load_config():
    s = settings.get("ai") or {}
    known = {k: s[k] for k in Config.__dataclass_fields__ if k in s}
    return Config(**known)


def save_config(cfg):
    settings.load()["ai"].update(asdict(cfg))
    settings.save()


def needs_key(provider):
    return PROVIDERS.get(provider, PROVIDERS["anthropic"])["key"]


def _account(provider):
    return "%s-api-key" % provider


def api_key(provider):
    env = PROVIDERS.get(provider, {}).get("env")
    if env and os.environ.get(env):
        return os.environ[env]
    return settings.lookup_secret(SERVICE, _account(provider)) or ""


def save_api_key(provider, key):
    settings.store_secret(SERVICE, _account(provider), key)


def collect(doc, images=True, max_pages=MAX_PAGES):
    """Content blocks: text per page, page images for handwritten or text-less pages.

    Blocks use the Anthropic shape; ``send`` converts them for OpenAI-style servers.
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


SHEET_TASK = "Erstelle daraus den Lernzettel."
CARDS_SYSTEM = """Du erstellst aus Notizen Lernkarten (Karteikarten) auf Deutsch.
- Jede Karte prüft genau einen Begriff, eine Formel, einen Zusammenhang oder ein Datum.
- Vorderseite: eine kurze Frage. Rückseite: eine knappe, vollständige Antwort.
- Formeln in LaTeX mit $…$.
- Übernimm nur Inhalte aus den Notizen.
- Antworte ausschließlich mit einem JSON-Array: [{"front": "…", "back": "…"}, …]"""
CARDS_TASK = "Erstelle daraus 10 bis 30 Lernkarten."


def build_request(blocks, title, model=MODEL, system=SYSTEM, task=SHEET_TASK):
    """Anthropic Messages API body."""
    content = [{"type": "text", "text": "Notizbuch: %s\n%s" % (title, task)}] + blocks
    return {"model": model, "max_tokens": MAX_TOKENS, "system": system,
            "messages": [{"role": "user", "content": content}]}


def build_chat_request(blocks, title, model, system=SYSTEM, task=SHEET_TASK):
    """OpenAI Chat Completions body (also used by Ollama)."""
    content = []
    for b in [{"type": "text", "text": "Notizbuch: %s\n%s" % (title, task)}] + blocks:
        if b["type"] == "image":
            src = b["source"]
            url = "data:%s;base64,%s" % (src["media_type"], src["data"])
            content.append({"type": "image_url", "image_url": {"url": url}})
        else:
            content.append({"type": "text", "text": b["text"]})
    return {"model": model, "max_tokens": MAX_TOKENS,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}


def _prepare(cfg, key, blocks, title, system=SYSTEM, task=SHEET_TASK):
    r = cfg.resolved()
    if r["kind"] == "anthropic":
        headers = {"anthropic-version": "2023-06-01", "content-type": "application/json"}
        if key:
            headers["x-api-key"] = key
        return r["url"] + "/v1/messages", headers, build_request(blocks, title, r["model"], system, task)
    headers = {"content-type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    return r["url"] + "/chat/completions", headers, build_chat_request(blocks, title, r["model"], system, task)


def _extract(kind, data):
    if kind == "anthropic":
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    else:
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
    text = text.strip()
    if not text:
        raise AIError("Das Modell hat keinen Text geliefert")
    return text


def _post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8"))


def send(cfg, blocks, title, key, post=None, system=SYSTEM, task=SHEET_TASK):
    """Call the configured provider and return the Markdown answer.

    ``post(url, headers, body) -> dict`` replaces the HTTP call (used in tests).
    """
    post = post or _post
    url, headers, body = _prepare(cfg, key, blocks, title, system, task)
    try:
        data = post(url, headers, body)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        e.close()
        try:
            detail = json.loads(detail).get("error", {}).get("message", detail)
        except (ValueError, AttributeError):
            pass
        raise AIError("API-Fehler %d: %s" % (e.code, detail)) from e
    except urllib.error.URLError as e:
        raise AIError("Keine Verbindung zu %s: %s" % (url, e.reason)) from e
    return _extract(cfg.resolved()["kind"], data)


def study_sheet(doc, cfg, key, post=None):
    """Markdown study sheet for a notebook.  Raises ``AIError`` with a German message on failure."""
    if needs_key(cfg.provider) and not key:
        raise AIError("Kein API-Schlüssel hinterlegt")
    blocks, skipped = collect(doc, images=cfg.images)
    md = send(cfg, blocks, doc.title or "Notizbuch", key, post=post)
    if skipped:
        md += "\n\n*Hinweis: Nur die ersten %d Seiten wurden berücksichtigt.*" % MAX_PAGES
    return md


def flashcards(doc, cfg, key, post=None):
    """Flashcards [{"front", "back"}] for a notebook.  Raises ``AIError`` on failure."""
    if needs_key(cfg.provider) and not key:
        raise AIError("Kein API-Schlüssel hinterlegt")
    blocks, _ = collect(doc, images=cfg.images)
    answer = send(cfg, blocks, doc.title or "Notizbuch", key, post=post, system=CARDS_SYSTEM, task=CARDS_TASK)
    start, end = answer.find("["), answer.rfind("]")
    try:
        cards = json.loads(answer[start:end + 1]) if start >= 0 < end else None
    except ValueError:
        cards = None
    if not isinstance(cards, list):
        raise AIError("Das Modell hat keine Lernkarten im erwarteten Format geliefert")
    out = [{"front": str(c.get("front", "")).strip(), "back": str(c.get("back", "")).strip()}
           for c in cards if isinstance(c, dict)]
    out = [c for c in out if c["front"] and c["back"]]
    if not out:
        raise AIError("Das Modell hat keine Lernkarten geliefert")
    return out
