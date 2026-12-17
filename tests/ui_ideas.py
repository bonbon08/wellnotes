# Sidebar layout, Markdown notes, text over several lines, whiteboards, flashcards,
# voice notes/videos, the web link and the .wellnotes bundle.
#
#   GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
#     python3 tests/harness.py tests/ui_ideas.py
import json as _json
import math as _math
import os as _os
import tempfile as _tempfile
import urllib.request as _url

from wellnotes import fileformat as _ff
from wellnotes import render as _render
from wellnotes import wellformat as _wf

_tmp = _tempfile.mkdtemp(prefix="wn-ideas-")
W = lambda: None  # noqa: E731


def _ed():
    return app.window.editors[-1]


def s_open():
    doc = _ff.new_notebook("Ideen", paper="lined")
    path = _os.path.join(app.window.library.root, "Ideen.goodnotes")
    doc.path = path
    _ff.save(doc, path)
    app.window.set_default_size(1280, 860)
    app.window.open_document(path, doc)


def s_sidebar():
    ed = _ed()
    app.window.set_layout("sidebar")
    check(ed.layout == "sidebar", "Seitenleisten-Bedienung aktiv")
    check(ed.side_holder.get_visible() and not ed.toolbar_scroller.get_visible(), "Werkzeugspalte statt Leiste")
    check(not ed.header.get_visible(), "Kopfleiste ausgeblendet")
    check(set(ed.tool_buttons) == {"pen", "highlighter", "eraser", "shape", "lasso", "text"}, "alle Werkzeuge da")
    ed.tool_buttons["highlighter"].set_active(True)
    check(app.window.tools.tool == "highlighter", "Werkzeug über Seitenleiste wählbar")
    check(ed.options.get_visible_child_name() == "highlighter", "Einstellungen zum Werkzeug angezeigt")
    ed.tool_buttons["pen"].set_active(True)


def s_sidebar_shot():
    c = _ed().canvas
    drag(c, [(400 + 120 * _math.cos(t / 20 * 6.3), 300 + 60 * _math.sin(t / 20 * 6.3)) for t in range(21)])
    shot("ideas-sidebar")


def s_markdown():
    ed = _ed()
    ed.actions.activate_action("markdown-view", None)
    check(ed.content_stack.get_visible_child_name() == "md", "MD-Ansicht offen")
    ed.md_buffer.set_text("# Notizen\n\nDie **Kraft** ist $F = m \\cdot a$.")
    check("Kraft" in ed.doc.notes and ed.doc.dirty, "Notizen im Heft gespeichert")
    shot("ideas-markdown")


def s_markdown_pages():
    ed = _ed()
    n = len(ed.doc.pages)
    ed._notes_as_pages()
    check(len(ed.doc.pages) == n + 1, "Notizen als Seite eingefügt")
    check(ed.content_stack.get_visible_child_name() == "draw", "zurück beim Zeichnen")


def s_classic():
    ed = _ed()
    ed.actions.activate_action("sidebar-layout", None)  # "nach oben schieben"
    check(ed.layout == "classic" and ed.toolbar_scroller.get_visible(), "Werkzeuge wieder oben")
    check(ed.header.get_visible(), "Kopfleiste wieder da")
    ed.canvas.scroll_to_page(0)


def s_text_lines():
    ed = _ed()
    c = ed.canvas
    ed._select_tool("text")
    app.window.tools.text_size = 56
    x, y = c.to_screen(0, 300, 600)
    c._on_drag_begin(Gesture(), x, y)
    c._on_drag_end(Gesture(), 0, 0)
    te = c._text_editor
    step = _render.paper_lines(ed.doc.pages[0])[0]
    check(te is not None and abs(te["line_h"] - 2 * step) < 0.01, "Überschrift belegt zwei Linien")
    te["view"].get_buffer().set_text("Überschrift")
    c.commit_text()
    app.window.tools.text_size = 28
    x, y = c.to_screen(0, 300, 700)
    c._on_drag_begin(Gesture(), x, y)
    c._on_drag_end(Gesture(), 0, 0)
    te = c._text_editor
    check(te is not None and abs(te["line_h"] - step) < 0.01, "normaler Text belegt eine Linie")
    te["view"].get_buffer().set_text("Normaler Text")
    c.commit_text()


def s_cards():
    ed = _ed()
    c = ed.canvas
    page = ed.doc.pages[0]
    c.select(page, {e.id for e in page.elements if e.kind == "text"})
    ed.card_from_selection()
    check(len(ed.doc.attachments) > 0, "Auswahl als Kartenbild gespeichert")
    from wellnotes import cards
    card = cards.new_card("Was ist F?", "m · a")
    ed.doc.cards.append(card)
    cards.answer(card, True)
    check(card["box"] == 2 and not cards.is_due(card), "Gewusst: ein Fach weiter, später fällig")
    cards.answer(card, False)
    check(card["box"] == 1 and cards.is_due(card), "Nicht gewusst: zurück in Fach 1")
    shot("ideas-cards")


def s_cards_close():
    # close the card dialog that card_from_selection opened
    dlg = app.window.get_visible_dialog()
    if dlg:
        dlg.force_close()


def s_voice():
    import struct
    import wave
    path = _os.path.join(_tmp, "ton.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * _math.sin(i / 8))) for i in range(16000)))
    ed = _ed()
    with open(path, "rb") as f:
        ed._place_media(f.read(), "ton.wav", "audio")
    el = ed._selected_media()
    check(el is not None and el.media_type == "audio" and el.media in ed.doc.attachments, "Sprachnotiz eingefügt")


def s_collab():
    ed = _ed()
    s = ed.start_collab()
    base = s.local_url()
    check("/" + s.token + "/" in s.url(), "Link enthält Zugangsschlüssel")
    result = {}

    def worker():
        try:
            result["html"] = _url.urlopen(base, timeout=5).read()
            result["state"] = _json.loads(_url.urlopen(base + "state", timeout=5).read())
            req = _url.Request(base + "stroke", method="POST", headers={"Content-Type": "application/json"},
                               data=_json.dumps({"page": 0, "points": [[100, 1000, .5], [300, 1100, .5]],
                                                 "color": [0.8, 0.1, 0.1], "width": 3}).encode())
            result["post"] = _json.loads(_url.urlopen(req, timeout=5).read())
            result["png"] = _url.urlopen(base + "page/0.png", timeout=10).read()[:8]
            try:
                _url.urlopen(base.replace(s.token, "falsch") + "state", timeout=5)
                result["bad"] = 200
            except Exception as e:
                result["bad"] = getattr(e, "code", 0)
        except Exception as e:
            result["error"] = repr(e)
    import threading
    t = threading.Thread(target=worker)
    t.start()
    while t.is_alive():
        GLib.MainContext.default().iteration(False)
    check("error" not in result, "Web-Link antwortet (%s)" % result.get("error", "ok"))
    check(b"WellNotes" in result.get("html", b""), "Web-Seite ausgeliefert")
    check(result.get("state", {}).get("title") == "Ideen", "Zustand des Hefts")
    check(result.get("post", {}).get("ok"), "Strich aus dem Browser angenommen")
    check(result.get("png") == b"\x89PNG\r\n\x1a\n", "Seitenbild als PNG")
    check(result.get("bad") == 404, "falscher Schlüssel abgewiesen")
    red = [e for e in ed.doc.pages[0].elements if e.kind == "stroke" and e.color[0] > 0.7]
    check(len(red) == 1, "Browser-Strich im Heft")
    ed.stop_collab()


def s_whiteboard():
    doc = _ff.new_notebook("Tafel", paper="dotted", whiteboard=True)
    path = _os.path.join(app.window.library.root, "Tafel.goodnotes")
    doc.path = path
    _ff.save(doc, path)
    ed = app.window.open_document(path, doc)
    page = doc.pages[0]
    w0 = page.width
    from wellnotes.model import Stroke
    ed.canvas.add_elements(page, [Stroke([(w0 - 50, 200, .5), (w0 - 10, 260, .5)])])
    check(page.width > w0, "Whiteboard wächst am Rand (%d → %d)" % (w0, page.width))


def s_bundle():
    ed = app.window.editors[0]
    ed.save(sync=True)
    out = _os.path.join(_tmp, "Ideen.wellnotes")
    m = _wf.export_doc(ed._snapshot(), out)
    import zipfile
    names = set(zipfile.ZipFile(out).namelist())
    for n in ("files.json", "Ideen.goodnotes", "Ideen.pdf", "Ideen.md", "Notizen/notizen.md",
              "Notizen/lernkarten.json"):
        check(n in names, ".wellnotes enthält " + n)
    check(any(n.startswith("voice/") for n in names), ".wellnotes enthält voice/")
    check(any(n.startswith("P-ascii/") for n in names), ".wellnotes enthält P-ascii/")
    check(m["pages"] == len(ed.doc.pages), "files.json beschreibt das Heft")
    doc = _wf.import_doc(out)
    check(doc.notes == ed.doc.notes and len(doc.cards) == len(ed.doc.cards), "Import bringt Notizen und Karten")
    check(len(doc.pages) == len(ed.doc.pages), "Import bringt alle Seiten")


steps += [s_open, W, s_sidebar, W, s_sidebar_shot, W, s_markdown, W, s_markdown_pages, W, s_classic, W,
          s_text_lines, W, s_cards, W, s_cards_close, W, s_voice, W, s_collab, W, s_whiteboard, W, s_bundle]
