"""The ``.wellnotes`` bundle: one ZIP with everything belonging to a notebook.

Layout::

    files.json            what is in the bundle (read first on import)
    <Titel>.goodnotes     the notebook itself (GoodNotes-compatible, lossless WellNotes data inside)
    <Titel>.pdf           the pages as PDF
    <Titel>.md            plain text view; pictures and handwritten pages as ASCII art
    Notizen/notizen.md    the Markdown notes written about the notebook
    Notizen/lernkarten.md the flashcards, readable
    Notizen/lernkarten.json
    P-ascii/              every picture (and handwritten page) as ASCII art
    voice/                voice notes as audio files
    video/                embedded videos

Importing only needs the ``.goodnotes`` file; the notes are taken from
``Notizen/`` so edits made there (e.g. in a text editor) are kept.
"""

import datetime
import json
import os
import re
import tempfile
import zipfile

from . import __version__, fileformat, ocr, render

EXT = ".wellnotes"
FORMAT = "wellnotes-bundle"
RAMP = "@%#*+=-:. "  # dark -> light
ASCII_COLS = 80


def _safe_name(title):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", title or "").strip(" .")
    return name or "Notizbuch"


# ----------------------------------------------------------------------
# ASCII art

def ascii_art(surf, cols=ASCII_COLS):
    """ASCII picture of a cairo ARGB32 surface (composited on white).  Characters are about twice
    as high as wide, so every text row covers two columns' worth of pixels."""
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    if w <= 0 or h <= 0:
        return ""
    cols = max(8, min(cols, w))
    cell = w / cols
    rows = max(1, int(h / (cell * 2)))
    data = surf.get_data()
    stride = surf.get_stride()
    lines = []
    for r in range(rows):
        line = []
        for c in range(cols):
            total = 0.0
            n = 0
            for sy in (0.25, 0.75):
                for sx in (0.25, 0.75):
                    x = min(w - 1, int((c + sx) * cell))
                    y = min(h - 1, int((r + sy) * cell * 2))
                    i = y * stride + x * 4
                    b, g, rr, a = data[i], data[i + 1], data[i + 2], data[i + 3]
                    # premultiplied over white
                    lum = (0.299 * rr + 0.587 * g + 0.114 * b + (255 - a)) / 255
                    total += min(1.0, lum)
                    n += 1
            line.append(RAMP[min(len(RAMP) - 1, int(total / n * len(RAMP)))])
        lines.append("".join(line).rstrip())
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return "\n".join(lines)


def _page_surface(page, res, width=640):
    return render.page_surface(page, res, width / page.width)


# ----------------------------------------------------------------------
# text view

def _reading_order(elements):
    return sorted(elements, key=lambda e: (round(e.bbox()[1] / 20), e.bbox()[0]))


def markdown_view(doc, res, lang=ocr.DEFAULT_LANG, files=None, pictures=True):
    """Return (markdown, extra files) for the plain text view.  ``files`` collects
    {bundle path: bytes} for ASCII pictures and media referenced from the text.
    Without ``pictures`` only the text is returned (no ASCII art, no media, no notes)."""
    files = {} if files is None else files
    out = ["# %s" % doc.title, ""]
    pic = 0
    for n, page in enumerate(doc.pages, start=1):
        out += ["## Seite %d" % n, ""]
        strokes = [e for e in page.elements if e.kind == "stroke"]
        handwriting = None
        if strokes:
            key = ocr.stroke_key(page.width, page.height, [e.to_json() for e in strokes], lang)
            handwriting = ocr.load_text(doc.id, page.id, key)
        for el in _reading_order(page.elements):
            if el.kind == "text" and el.text.strip():
                out += [el.text.strip(), ""]
            elif el.kind == "image" and el.tex:
                out += ["$$%s$$" % el.tex, ""]
            elif el.kind == "image" and not pictures:
                continue
            elif el.kind == "image" and el.media:
                folder = "voice" if el.media_type == "audio" else "video"
                name = "%02d-%s" % (n, _safe_name(el.name or (el.media + (".ogg" if folder == "voice" else ""))))
                files["%s/%s" % (folder, name)] = doc.attachments.get(el.media, b"")
                label = "Sprachnotiz" if folder == "voice" else "Video"
                out += ["%s: [%s](%s/%s)" % (label, el.name or name, folder, name), ""]
            elif el.kind == "image":
                surf = res.image(el.att)
                if surf is None:
                    continue
                pic += 1
                art = ascii_art(surf)
                files["P-ascii/bild-%02d.txt" % pic] = (art + "\n").encode()
                out += ["Bild %d (P-ascii/bild-%02d.txt):" % (pic, pic), "", "```text", art, "```", ""]
        if handwriting:
            out += ["**Handschrift (erkannt):**", "", handwriting.strip(), ""]
        if strokes and pictures:
            art = ascii_art(_page_surface(page, res))
            files["P-ascii/seite-%02d.txt" % n] = (art + "\n").encode()
            if not handwriting:
                out += ["Handschrift auf dieser Seite (P-ascii/seite-%02d.txt):" % n, "", "```text", art, "```", ""]
    if pictures and doc.notes.strip():
        out += ["## Notizen", "", doc.notes.strip(), ""]
    return "\n".join(out).rstrip() + "\n", files


def cards_markdown(doc):
    out = ["# Lernkarten – %s" % doc.title, ""]
    for i, c in enumerate(doc.cards, start=1):
        out += ["## Karte %d" % i, "", "**Frage:** %s" % (c.get("front") or "(Bild)"), "",
                "**Antwort:** %s" % (c.get("back") or ""), ""]
    return "\n".join(out)


# ----------------------------------------------------------------------
# export / import

def export_doc(doc, path, res=None, lang=ocr.DEFAULT_LANG):
    res = res or render.ResourceCache(doc)
    base = _safe_name(doc.title)
    entries = []
    files = {}

    def add(name, data, kind, desc):
        files[name] = data
        entries.append({"path": name, "type": kind, "description": desc})

    with tempfile.TemporaryDirectory(prefix="wellnotes-export-") as tmp:
        gn_path = os.path.join(tmp, base + fileformat.EXT)
        keep_path = doc.path
        fileformat.save(doc, gn_path, res)
        doc.path = keep_path
        with open(gn_path, "rb") as f:
            add(base + fileformat.EXT, f.read(), "goodnotes", "Das Notizbuch (GoodNotes-Format, verlustfrei)")
        pdf_path = os.path.join(tmp, base + ".pdf")
        render.export_pdf(doc, res, pdf_path)
        with open(pdf_path, "rb") as f:
            add(base + ".pdf", f.read(), "pdf", "Alle Seiten als PDF")
    md, extra = markdown_view(doc, res, lang)
    add(base + ".md", md.encode(), "markdown", "Reine Textansicht, Bilder als ASCII")
    add("Notizen/notizen.md", (doc.notes or "").encode(), "notes", "Notizen zum Notizbuch (Markdown)")
    add("Notizen/lernkarten.json", json.dumps(doc.cards, ensure_ascii=False, indent=1).encode(), "cards",
        "Lernkarten (maschinenlesbar)")
    add("Notizen/lernkarten.md", cards_markdown(doc).encode(), "cards-text", "Lernkarten zum Lesen")
    for card in doc.cards:
        if card.get("image") and card["image"] in doc.attachments:
            add("Notizen/lernkarten/%s.png" % card["image"], doc.attachments[card["image"]], "card-image",
                "Bild einer Lernkarte")
    for name, data in sorted(extra.items()):
        kind = {"P-ascii": "ascii", "voice": "voice", "video": "video"}[name.split("/")[0]]
        desc = {"ascii": "Bild als ASCII", "voice": "Sprachnotiz", "video": "Video"}[kind]
        add(name, data, kind, desc)
    manifest = {
        "format": FORMAT, "version": 1, "app": "WellNotes %s" % __version__, "id": doc.id, "title": doc.title,
        "pages": len(doc.pages), "cards": len(doc.cards),
        "exported": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "notebook": base + fileformat.EXT, "entries": entries,
    }
    fd, tmp = tempfile.mkstemp(prefix=".wellnotes-", suffix=EXT, dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("files.json", json.dumps(manifest, ensure_ascii=False, indent=1))
            for name, data in files.items():
                stored = name.endswith((fileformat.EXT, ".pdf", ".ogg", ".png")) or name.startswith("video/")
                z.writestr(name, data, compress_type=zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return manifest


def read_manifest(path):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("files.json"))
    if manifest.get("format") != FORMAT:
        raise ValueError("Keine WellNotes-Datei")
    return manifest


def import_doc(path):
    """Load the notebook from a ``.wellnotes`` bundle (the returned document has no path yet)."""
    manifest = read_manifest(path)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        nb = manifest.get("notebook")
        if nb not in names:
            nb = next((n for n in names if n.endswith(fileformat.EXT) and "/" not in n), None)
        if nb is None:
            raise ValueError("Die Datei enthält kein Notizbuch")
        with tempfile.TemporaryDirectory(prefix="wellnotes-import-") as tmp:
            gn_path = os.path.join(tmp, "notebook" + fileformat.EXT)
            with open(gn_path, "wb") as f:
                f.write(z.read(nb))
            doc = fileformat.load(gn_path)
        doc.path = None
        doc.title = manifest.get("title") or doc.title
        if "Notizen/notizen.md" in names:
            doc.notes = z.read("Notizen/notizen.md").decode("utf-8", "replace")
        if "Notizen/lernkarten.json" in names:
            try:
                cards = json.loads(z.read("Notizen/lernkarten.json"))
                if isinstance(cards, list):
                    doc.cards = [c for c in cards if isinstance(c, dict)]
            except ValueError:
                pass
        for c in doc.cards:
            img = "Notizen/lernkarten/%s.png" % c.get("image")
            if c.get("image") and c["image"] not in doc.attachments and img in names:
                doc.attachments[c["image"]] = z.read(img)
    return doc
