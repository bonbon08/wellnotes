# Selection action bar: hidden while a selection is dragged, back after the drop.
# Run via tests/harness.py (see docs/technical/11-testen.md).  The harness provides
# app, steps, check, Gesture and LIB-style environment variables.
import os

from wellnotes import fileformat
from wellnotes.model import Text

state = {}


def s_open():
    doc = fileformat.new_notebook("Leiste", "a4", "lined", "white")
    doc.pages[0].elements.append(Text("Ziehen", 200, 300, 300, 28.0))
    path = os.path.join(os.environ["WELLNOTES_LIBRARY"], "Leiste.goodnotes")
    doc.path = path
    fileformat.save(doc, path)
    state["ed"] = app.window.open_document(path)
    check(state["ed"] is not None, "notebook opens")


def s_select():
    ed = state["ed"]
    canvas = ed.canvas
    canvas.tools.tool = "lasso"
    page = ed.doc.pages[0]
    canvas.select(page, {page.elements[0].id})
    check(bool(canvas.selection), "text box is selected")


def s_popover_shown():
    ed = state["ed"]
    check(ed.sel_popover.get_visible(), "action bar shown for the selection")
    x0, y0, x1, y1 = ed.canvas.selection["bbox"]
    sx, sy = ed.canvas.to_screen(0, (x0 + x1) / 2, (y0 + y1) / 2)
    state["start"] = (sx, sy)
    state["gesture"] = Gesture()
    ed.canvas._on_drag_begin(state["gesture"], sx, sy)


def s_popover_hidden_during_drag():
    ed = state["ed"]
    sx, sy = state["start"]
    ed.canvas._on_drag_update(state["gesture"], 0, -120)
    check(not ed.sel_popover.get_visible(), "action bar hidden while the selection is dragged up")


def s_drop():
    ed = state["ed"]
    sx, sy = state["start"]
    ed.canvas._on_drag_end(state["gesture"], 0, -120)
    check(ed.canvas._mode is None, "drag ended")


def s_popover_back():
    ed = state["ed"]
    check(ed.sel_popover.get_visible(), "action bar shown again after the drop")
    moved = ed.doc.pages[0].elements[0].y
    check(moved < 300, "text box moved up (y=%.1f)" % moved)


steps.extend([s_open, s_select, s_popover_shown, s_popover_hidden_during_drag, s_drop, s_popover_back])
