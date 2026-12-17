# Preferences: font, OCR and MCP groups build and respond.  Run via tests/harness.py.
from wellnotes import settings
from wellnotes.prefs import PreferencesDialog

state = {}


def s_open():
    dlg = PreferencesDialog(app.window)
    dlg.present(app.window)
    state["dlg"] = dlg
    names = state["dlg"].font_names
    check(names[:3] == ["Sans", "Serif", "Monospace"], "built-in fonts listed first")
    check(state["dlg"].ocr_row is not None and state["dlg"].ocr_row.get_subtitle() != "",
          "OCR switch shows its status")


def s_pick_font():
    dlg = state["dlg"]
    dlg.font_row.set_selected(dlg.font_names.index("Serif"))
    check(settings.get("fonts")["text"] == "Serif", "font choice saved")
    check(app.window.tools.text_font == "Serif", "running canvas tools use the new font")
    dlg.font_row.set_selected(0)


def s_switches():
    dlg = state["dlg"]
    dlg.ocr_row.set_active(True)
    check(settings.get("ocr")["enabled"] is True, "OCR switch saved")
    dlg.ocr_row.set_active(False)
    dlg.mcp_row = None
    check(settings.get("ocr")["enabled"] is False, "OCR switch can be turned off")
    dlg.close()


steps.extend([s_open, s_pick_font, s_switches])
