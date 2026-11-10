"""MCP server giving AI assistants access to the WellNotes library.

Start it with ``wellnotes-mcp`` (stdio transport).  Example client config::

    {"mcpServers": {"wellnotes": {"command": "wellnotes-mcp"}}}

Reading is always allowed.  Writing is off by default: pass ``--allow-write``
or turn on "KI darf Textfelder hinzufügen" in the settings.  Even then it only
adds text boxes to existing notebooks that the WellNotes window does not have
open, and it leaves the GoodNotes data untouched.

Text comes from the text boxes of the lossless ``wellnotes.json`` model.
Handwriting is not converted to text unless local OCR is enabled and has run
for the page; then the recognised text is returned as ``handwriting_text``.
Notebooks that GoodNotes changed after WellNotes saved them (signature
mismatch) are read from the GoodNotes data instead, which has no text boxes.

Requires the ``mcp`` package.  This module does not import GTK, so it runs headless.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
import uuid
import zipfile

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import goodnotes as gn
from . import ocr, openreg

EXT = ".goodnotes"
SNIPPET_CONTEXT = 80
MAX_TEXT_LEN = 5000

mcp = FastMCP(
    "wellnotes",
    instructions=(
        "Access to the WellNotes notebook library (handwritten notebooks, stored as .goodnotes "
        "files). Paths are relative to the library root. Page numbers are 1-based. Handwriting is "
        "not transcribed unless local OCR has run; typed text boxes are always returned as text."
    ),
)


# ----------------------------------------------------------------------
# settings and library location (mirror wellnotes.settings / library without GTK)

def _config_home():
    return os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")


def _app_settings():
    try:
        with open(os.path.join(_config_home(), "wellnotes", "settings.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _documents_dir():
    try:
        with open(os.path.join(_config_home(), "user-dirs.dirs"), encoding="utf-8") as f:
            for line in f:
                m = re.match(r'\s*XDG_DOCUMENTS_DIR="(.*)"', line)
                if m:
                    return os.path.expandvars(m.group(1))
    except OSError:
        pass
    return os.path.expanduser("~")


def library_root():
    root = os.environ.get("WELLNOTES_LIBRARY") or _app_settings().get("library") or ""
    if not root:
        root = os.path.join(_documents_dir(), "WellNotes")
    return os.path.realpath(os.path.expanduser(root))


def _ocr_lang():
    return _app_settings().get("ocr", {}).get("lang") or ocr.DEFAULT_LANG


def _inside_library(rel, want_file):
    """Resolve a library-relative path and refuse anything outside the library."""
    root = library_root()
    full = os.path.realpath(os.path.join(root, rel or ""))
    if os.path.commonpath([root, full]) != root:
        raise ValueError("Path is outside the WellNotes library: %s" % rel)
    if want_file:
        if not full.endswith(EXT) or not os.path.isfile(full):
            raise ValueError("No notebook (%s file) at: %s" % (EXT, rel))
    elif not os.path.isdir(full):
        raise ValueError("No folder at: %s" % rel)
    return full


def _notebook_files(folder=""):
    """Yield absolute paths of all notebooks below ``folder``, skipping hidden and temp files."""
    root = library_root()
    base = _inside_library(folder, want_file=False)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            full = os.path.realpath(os.path.join(dirpath, name))
            if name.endswith(EXT) and not name.startswith(".") and os.path.commonpath([root, full]) == root:
                yield full


def _rel(full):
    return os.path.relpath(full, library_root())


def _title_from_path(path):
    title = os.path.splitext(os.path.basename(path))[0]
    # Notion exports append a 32-digit hex id to every page name.
    return re.sub(r"\s+[0-9a-f]{32}$", "", title) or title


def _iso(ts):
    return datetime.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


# ----------------------------------------------------------------------
# reading notebooks

def _page_summary(number, page_id, width, height, background, elements, handwriting):
    texts = [e for e in elements if e.get("kind") == "text" and str(e.get("text", "")).strip()]
    texts.sort(key=lambda e: (e.get("y", 0), e.get("x", 0)))  # reading order
    return {
        "page": number,
        "width": width,
        "height": height,
        "background": background,
        "text": "\n\n".join(str(e["text"]) for e in texts),
        "handwriting_text": handwriting,
        "strokes": sum(1 for e in elements if e.get("kind") == "stroke"),
        "images": sum(1 for e in elements if e.get("kind") == "image"),
    }


def _read_wellnotes_pages(meta, lang):
    doc_id = meta.get("id", "")
    pages = []
    for i, p in enumerate(meta.get("pages", []), start=1):
        handwriting = None
        if p.get("id"):
            key = ocr.key_for_page_json(p, lang)
            handwriting = ocr.load_text(doc_id, p["id"], key)
        pages.append(_page_summary(i, p.get("id"), p.get("width"), p.get("height"),
                                   p.get("background", {}).get("kind", "blank"), p.get("elements", []),
                                   handwriting))
    return pages


def _read_goodnotes_pages(path):
    g = gn.read_goodnotes(path)
    pages = []
    for i, gp in enumerate(g.pages, start=1):
        elements = []
        for el in gp.elements:
            if el["kind"] == "stroke":
                # One element per stroke group; count each path as a stroke.
                elements.extend({"kind": "stroke"} for _ in el.get("paths", []))
            elif el["kind"] == "image":
                elements.append({"kind": "image"})
        background = "pdf" if gp.template_att else "blank"
        pages.append(_page_summary(i, None, gp.width, gp.height, background, elements, None))
    return g.title, pages


def read_notebook(path):
    """Return a dict with ``title``, ``source`` ("wellnotes" or "goodnotes"), ``id`` and ``pages``."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        events = z.read("index.events.pb") if "index.events.pb" in names else b""
        if "wellnotes.json" in names:
            meta = json.loads(z.read("wellnotes.json"))
            sig = meta.get("gn_signature")
            if not sig or sig == hashlib.sha1(events).hexdigest():
                return {"title": meta.get("title") or _title_from_path(path), "source": "wellnotes",
                        "id": meta.get("id", ""), "pages": _read_wellnotes_pages(meta, _ocr_lang())}
    title, pages = _read_goodnotes_pages(path)
    return {"title": title or _title_from_path(path), "source": "goodnotes", "id": "", "pages": pages}


# ----------------------------------------------------------------------
# tools: reading

@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_notebooks(folder: str = "") -> dict:
    """List the notebooks in the WellNotes library, optionally only those inside a subfolder.

    Returns the library root and, per notebook, its relative path (use it as ``path``
    in the other tools), title, page count and last modification time (ISO 8601).
    """
    notebooks = []
    for full in _notebook_files(folder):
        nb = read_notebook(full)
        notebooks.append({
            "path": _rel(full),
            "title": nb["title"],
            "pages": len(nb["pages"]),
            "source": nb["source"],
            "modified": _iso(os.path.getmtime(full)),
        })
    return {"library": library_root(), "notebooks": notebooks}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def get_notebook(path: str, pages: list[int] | None = None) -> dict:
    """Read a notebook: its title and, per page, the typed text and handwriting statistics.

    ``path`` is relative to the library root (see ``list_notebooks``).  ``pages`` optionally
    limits the result to these 1-based page numbers.  ``handwriting_text`` is the local OCR
    result for the page, or null if OCR has not run for its current handwriting.
    ``strokes`` and ``images`` only count the drawn elements on a page.
    """
    full = _inside_library(path, want_file=True)
    nb = read_notebook(full)
    all_pages = nb["pages"]
    if pages is not None:
        bad = [n for n in pages if not 1 <= n <= len(all_pages)]
        if bad:
            raise ValueError("Page numbers out of range (1-%d): %s" % (len(all_pages), bad))
        selected = [all_pages[n - 1] for n in pages]
    else:
        selected = all_pages
    return {"path": _rel(full), "title": nb["title"], "source": nb["source"], "page_count": len(all_pages),
            "pages": selected}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def search_notebooks(query: str, folder: str = "", limit: int = 20) -> dict:
    """Search the typed text and OCR text of all notebooks (case-insensitive substring match).

    Returns up to ``limit`` hits with notebook path, title, page number and a snippet.
    Handwriting is only searchable where local OCR has run.
    """
    needle = query.strip().lower()
    if not needle:
        raise ValueError("query must not be empty")
    hits = []
    for full in _notebook_files(folder):
        nb = read_notebook(full)
        for page in nb["pages"]:
            for field in ("text", "handwriting_text"):
                text = page.get(field) or ""
                pos = text.lower().find(needle)
                if pos < 0:
                    continue
                start = max(0, pos - SNIPPET_CONTEXT)
                end = pos + len(needle) + SNIPPET_CONTEXT
                hits.append({"path": _rel(full), "title": nb["title"], "page": page["page"],
                             "snippet": text[start:end].strip(),
                             "from": "typed text" if field == "text" else "handwriting (OCR)"})
                if len(hits) >= limit:
                    return {"query": query, "hits": hits, "truncated": True}
                break
    return {"query": query, "hits": hits, "truncated": False}


# ----------------------------------------------------------------------
# tools: writing (only registered when writing is allowed)

def _rewrite_meta(path, change):
    """Apply ``change(meta)`` to wellnotes.json and rewrite the file, keeping every other entry byte for byte."""
    folder = os.path.dirname(path)
    tmp_path = os.path.join(folder, ".wellnotes-mcp-%s%s" % (uuid.uuid4().hex, EXT))
    try:
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as dst:
            meta = json.loads(src.read("wellnotes.json"))
            change(meta)
            meta["modified"] = time.time()
            for info in src.infolist():
                if info.filename == "wellnotes.json":
                    dst.writestr("wellnotes.json", json.dumps(meta, separators=(",", ":")))
                else:
                    dst.writestr(info, src.read(info.filename), compress_type=info.compress_type)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def add_text_box(path: str, page: int, text: str, x: float = 60.0, y: float = 60.0,
                 width: float | None = None, size: float = 28.0) -> dict:
    """Add a text box with ``text`` to an existing page of a notebook.

    ``page`` is 1-based.  ``x`` and ``y`` are in page units from the top left (a page
    is about 1091 wide and 1543 high for A4).  ``width`` defaults to the rest of the
    line.  The notebook must not be open in WellNotes; close it there first.  Only the
    text box is added; no pages are created or removed.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError("text must not be empty")
    if len(text) > MAX_TEXT_LEN:
        raise ValueError("text is longer than %d characters" % MAX_TEXT_LEN)
    full = _inside_library(path, want_file=True)
    if openreg.is_open(full):
        raise ValueError("Das Heft ist gerade in WellNotes geöffnet. Bitte schließe es dort und versuche es erneut.")
    nb = read_notebook(full)
    if nb["source"] != "wellnotes":
        raise ValueError("Dieses Heft kann nicht geändert werden: Es wurde nur aus den GoodNotes-Daten gelesen. "
                         "Öffne und speichere es einmal in WellNotes.")
    if not 1 <= page <= len(nb["pages"]):
        raise ValueError("Page %d does not exist (1-%d)" % (page, len(nb["pages"])))
    element_id = str(uuid.uuid4()).upper()

    def change(meta):
        target = meta["pages"][page - 1]
        if not (0 <= x <= target["width"] and 0 <= y <= target["height"]):
            raise ValueError("Position (%g, %g) liegt außerhalb der Seite" % (x, y))
        box_w = width if width else max(120.0, target["width"] - x - 40)
        target["elements"].append({"kind": "text", "id": element_id, "text": text, "x": x, "y": y,
                                   "w": box_w, "size": size, "color": [0.08, 0.08, 0.1, 1.0], "font": "Sans"})

    _rewrite_meta(full, change)
    return {"path": _rel(full), "page": page, "id": element_id}


# ----------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(prog="wellnotes-mcp",
                                     description="MCP server with access to the WellNotes library.")
    parser.add_argument("--library", help="library folder (default: the one the app uses)")
    parser.add_argument("--allow-write", action="store_true",
                        help="allow adding text boxes to notebooks that are not open in WellNotes")
    args = parser.parse_args(argv)
    if args.library:
        os.environ["WELLNOTES_LIBRARY"] = args.library
    write = args.allow_write or bool(_app_settings().get("mcp", {}).get("write"))
    if write:
        mcp.add_tool(add_text_box, annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                                               idempotentHint=False))
    # stdout carries the protocol; log to stderr only.
    print("wellnotes-mcp: library %s, writing %s" % (library_root(), "allowed" if write else "off"),
          file=sys.stderr)
    mcp.run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
