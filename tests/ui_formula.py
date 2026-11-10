# Formulas, the formula dialog and background PDF import.  Run via tests/harness.py.
import os

import cairo

from wellnotes import fileformat
from wellnotes.dialogs import FormulaDialog, StudySheetDialog

LIB = os.environ["WELLNOTES_LIBRARY"]
W = lambda: None  # noqa: E731
state = {}


def s_init():
    state["win"] = app.window


def s_open():
    win = state["win"]
    doc = fileformat.new_notebook("Formeln", "a4", "lined", "white")
    p = os.path.join(LIB, "Formeln.goodnotes")
    doc.path = p
    fileformat.save(doc, p)
    state["ed"] = win.open_document(p)
    check(state["ed"] is not None, "notebook opens")


def formulas(ed):
    return [e for pg in ed.doc.pages for e in pg.elements if e.kind == "image" and e.tex]


def s_insert():
    ed = state["ed"]
    ed._place_formula(r"\vec{F} = m \cdot \vec{a}")
    fs = formulas(ed)
    check(len(fs) == 1 and fs[0].tex == r"\vec{F} = m \cdot \vec{a}", "formula inserted with its source")
    check(fs[0].w > 0 and fs[0].h > 0, "formula has a size")
    check(ed.doc.attachments.get(fs[0].att, b"").startswith(b"\x89PNG"), "formula image stored as PNG")
    ed._place_sel_popover()
    check(ed.formula_btn.get_visible(), "edit button shown for a selected formula")
    state["id"] = fs[0].id


def s_edit():
    ed = state["ed"]
    el = ed._selected_formula()
    check(el is not None and el.id == state["id"], "selected formula is found")
    ed._place_formula(r"E = m c^{2}", el)
    fs = formulas(ed)
    check(len(fs) == 1 and fs[0].id == state["id"] and fs[0].tex == r"E = m c^{2}", "formula edited in place")
    ed._place_sel_popover()


def s_dialog():
    d = FormulaDialog("a^2", lambda t: state.setdefault("applied", t))
    d.present(state["win"])
    state["dlg"] = d
    check(d.tex() == "a^2" and d.apply_btn.get_sensitive(), "dialog shows the formula and can apply")
    d.buffer.set_text("   ")
    d._render()
    check(not d.apply_btn.get_sensitive(), "empty formula cannot be applied")
    d.buffer.set_text(r"\frac{a}{b}")
    d._render()
    d._apply()
    check(state.get("applied") == r"\frac{a}{b}", "apply hands the source to the callback")


def s_import_start():
    win = state["win"]
    src = os.path.join(LIB, "..", "big.pdf")
    cr_surf = cairo.PDFSurface(src, 595, 842)
    cr = cairo.Context(cr_surf)
    for i in range(120):
        cr.select_font_face("Sans")
        cr.set_font_size(20)
        cr.move_to(60, 100)
        cr.show_text("Seite %d Kraftgesetz" % (i + 1))
        cr.show_page()
    cr_surf.finish()
    state["src"] = src
    win.show_library()
    win.library.import_paths([src], open_single=False)
    check(getattr(win.library, "_importing", False), "PDF import runs in the background")


def s_import_done():
    lib = state["win"].library
    check(not getattr(lib, "_importing", True), "background import finished")
    dest = os.path.join(LIB, "big.goodnotes")
    check(os.path.exists(dest), "imported PDF is in the library")
    if os.path.exists(dest):
        check(len(fileformat.load(dest).pages) == 120, "all 120 pages imported")


def s_study_dialog():
    from wellnotes import ai
    got = {}
    d = StudySheetDialog("Physik", ai.Config(provider="ollama"), {"ollama": False},
                         lambda cfg, key: got.update(cfg=cfg, key=key))
    d.present(state["win"])
    check(d.url.get_text() == ai.PROVIDERS["ollama"]["url"] and not d.key_group.get_visible() or
          d.key_group.get_visible() is False, "ollama needs no key row")
    d.images.set_active(False)
    d._start()
    cfg = got.get("cfg")
    check(cfg is not None and cfg.provider == "ollama" and not cfg.images and got["key"] is None,
          "study sheet dialog passes provider and options")


steps += [s_init, s_open, W, s_insert, W, s_edit, W, s_dialog, W, s_study_dialog, W, s_import_start, W, W, W, W, W, s_import_done, W]
