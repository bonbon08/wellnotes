"""Dialog for drawing your own handwriting font (see fontmaker.py)."""

import math

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from . import fontmaker as fm  # noqa: E402

PAD = 300  # px of the drawing box
SAMPLE = "Hallo Welt 123"


def _draw_strokes(cr, strokes, width, scale, color=(0.08, 0.08, 0.1)):
    cr.set_source_rgb(*color)
    cr.set_line_width(width * scale)
    cr.set_line_cap(1)  # round
    cr.set_line_join(1)
    for s in strokes:
        if not s:
            continue
        cr.move_to(s[0][0] * scale, s[0][1] * scale)
        if len(s) == 1:
            cr.line_to(s[0][0] * scale + 0.01, s[0][1] * scale)
        for x, y in s[1:]:
            cr.line_to(x * scale, y * scale)
        cr.stroke()


class GlyphPad(Gtk.DrawingArea):
    """Draw one character with pen, mouse or finger; coordinates are kept in font units."""

    def __init__(self, on_change):
        super().__init__(content_width=PAD, content_height=PAD, css_classes=["wn-glyph-pad"])
        self.on_change = on_change
        self.char = "a"
        self.strokes = []
        self.width = fm.DEFAULT_WIDTH
        self.set_draw_func(self._draw)
        self.set_cursor_from_name("crosshair")
        drag = Gtk.GestureDrag(button=0)
        drag.connect("drag-begin", self._begin)
        drag.connect("drag-update", self._update)
        drag.connect("drag-end", self._end)
        self.add_controller(drag)
        self._start = None

    def _unit(self):
        return fm.UPM / min(self.get_width() or PAD, self.get_height() or PAD)

    def _begin(self, g, x, y):
        self._start = (x, y)
        u = self._unit()
        self.strokes.append([[round(x * u, 1), round(y * u, 1)]])
        self.queue_draw()

    def _update(self, g, dx, dy):
        if self._start is None:
            return
        u = self._unit()
        x, y = self._start[0] + dx, self._start[1] + dy
        last = self.strokes[-1][-1]
        if math.hypot(x * u - last[0], y * u - last[1]) > 6:
            self.strokes[-1].append([round(x * u, 1), round(y * u, 1)])
            self.queue_draw()

    def _end(self, g, dx, dy):
        self._update(g, dx, dy)
        self._start = None
        self.on_change()

    def _draw(self, da, cr, w, h):
        side = min(w, h)
        s = side / fm.UPM
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(0, 0, side, side)
        cr.fill()
        # guide: the character in a normal font, very light
        cr.select_font_face("Sans")
        cr.set_font_size(fm.CAP_HEIGHT * s * 1.05)
        ext = cr.text_extents(self.char)
        cr.move_to((side - ext.x_advance) / 2, fm.ASCENT * s)
        cr.set_source_rgba(0.2, 0.4, 0.9, 0.12)
        cr.show_text(self.char)
        for y, label, alpha in ((fm.ASCENT - fm.CAP_HEIGHT, "Großbuchstaben", 0.35),
                                (fm.ASCENT - fm.X_HEIGHT, "x-Höhe", 0.35), (fm.ASCENT, "Grundlinie", 0.8),
                                (fm.ASCENT + fm.DESCENT * 0.8, "Unterlänge", 0.25)):
            cr.set_source_rgba(0.85, 0.3, 0.3, alpha) if label == "Grundlinie" else \
                cr.set_source_rgba(0.3, 0.45, 0.8, alpha)
            cr.set_line_width(1)
            cr.move_to(0, y * s)
            cr.line_to(side, y * s)
            cr.stroke()
            cr.set_font_size(10)
            cr.move_to(4, y * s - 3)
            cr.show_text(label)
        _draw_strokes(cr, self.strokes, self.width, s)
        cr.set_source_rgba(0, 0, 0, 0.3)
        cr.rectangle(0.5, 0.5, side - 1, side - 1)
        cr.set_line_width(1)
        cr.stroke()


class FontCreatorDialog(Adw.Dialog):
    """``on_installed(family)`` is called after the font was installed."""

    def __init__(self, window, on_installed, name="Meine Handschrift"):
        super().__init__(title="Eigene Schrift erstellen", content_width=860, content_height=640)
        self.window = window
        self.on_installed = on_installed
        self.project = fm.load_project(name)
        self.char = "a"
        self.buttons = {}
        self._loaded = False  # the pad shows self.char only after the first _select

        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        export = Gtk.Button(label="Als TTF exportieren…")
        export.connect("clicked", lambda b: self._export())
        hb.pack_start(export)
        install = Gtk.Button(label="Installieren & benutzen", css_classes=["suggested-action"])
        install.connect("clicked", lambda b: self._install())
        hb.pack_end(install)
        tv.add_top_bar(hb)

        outer = Gtk.Box(spacing=18, margin_top=12, margin_bottom=12, margin_start=18, margin_end=18)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, hexpand=True)
        self.name_row = Adw.EntryRow(title="Name der Schrift", text=self.project["name"])
        self.name_row.connect("changed", self._on_name)
        names = Gtk.ListBox(css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE)
        names.append(self.name_row)
        width_row = Adw.SpinRow.new_with_range(20, 140, 5)
        width_row.set_title("Strichstärke")
        width_row.set_value(self.project["width"])
        width_row.connect("notify::value", self._on_width)
        names.append(width_row)
        left.append(names)
        self.count = Gtk.Label(xalign=0, css_classes=["dim-label", "caption"])
        left.append(self.count)
        chars = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for title, cs in fm.CHARSETS:
            chars.append(Gtk.Label(label=title, xalign=0, css_classes=["heading"]))
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=16,
                               min_children_per_line=6, column_spacing=4, row_spacing=4, homogeneous=True)
            for ch in cs:
                b = Gtk.ToggleButton(label=ch, css_classes=["wn-glyph-button"])
                b.connect("clicked", lambda b, ch=ch: self._select(ch))
                flow.append(b)
                self.buttons[ch] = b
            chars.append(flow)
        left.append(Gtk.ScrolledWindow(child=chars, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        outer.append(left)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.char_label = Gtk.Label(css_classes=["title-2"])
        right.append(self.char_label)
        self.pad = GlyphPad(self._on_pad)
        self.pad.width = self.project["width"]
        right.append(self.pad)
        row = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        for icon, tip, fn in (("go-previous-symbolic", "Vorheriges Zeichen", lambda: self._step(-1)),
                              ("edit-undo-symbolic", "Letzten Strich entfernen", self._undo),
                              ("edit-clear-all-symbolic", "Zeichen leeren", self._clear),
                              ("go-next-symbolic", "Nächstes Zeichen", lambda: self._step(1))):
            b = Gtk.Button(icon_name=icon, tooltip_text=tip, css_classes=["circular"])
            b.connect("clicked", lambda b, fn=fn: fn())
            row.append(b)
        right.append(row)
        right.append(Gtk.Label(label="Vorschau", xalign=0, css_classes=["heading"], margin_top=8))
        self.preview = Gtk.DrawingArea(content_width=PAD, content_height=70)
        self.preview.set_draw_func(self._draw_preview)
        right.append(self.preview)
        outer.append(right)
        tv.set_content(outer)
        self.toasts = Adw.ToastOverlay(child=tv)
        self.set_child(self.toasts)
        self.connect("closed", lambda *a: self._save())
        self._select("a")

    # ------------------------------------------------------------------

    def _on_name(self, row):
        self.project["name"] = row.get_text().strip() or "Meine Handschrift"

    def _on_width(self, row, *a):
        self.project["width"] = row.get_value()
        self.pad.width = row.get_value()
        self.pad.queue_draw()
        self.preview.queue_draw()

    def _select(self, ch):
        if self._loaded:
            self._store_pad()
        self._loaded = True
        self.char = ch
        self.pad.char = ch
        self.pad.strokes = [list(map(list, s)) for s in self.project["glyphs"].get(ch, [])]
        self.pad.queue_draw()
        self.char_label.set_label("„%s“" % ch)
        for c, b in self.buttons.items():
            b.set_active(c == ch)
        self._update_marks()

    def _step(self, d):
        i = fm.ALL_CHARS.index(self.char)
        self._select(fm.ALL_CHARS[(i + d) % len(fm.ALL_CHARS)])

    def _undo(self):
        if self.pad.strokes:
            self.pad.strokes.pop()
            self._on_pad()

    def _clear(self):
        self.pad.strokes = []
        self._on_pad()

    def _on_pad(self):
        self._store_pad()
        self.pad.queue_draw()
        self.preview.queue_draw()
        self._update_marks()

    def _store_pad(self):
        if not self._loaded:
            return
        if self.pad.strokes:
            self.project["glyphs"][self.char] = [list(map(list, s)) for s in self.pad.strokes]
        else:
            self.project["glyphs"].pop(self.char, None)

    def _update_marks(self):
        for c, b in self.buttons.items():
            if c in self.project["glyphs"]:
                b.add_css_class("wn-glyph-done")
            else:
                b.remove_css_class("wn-glyph-done")
        n = len(self.project["glyphs"])
        self.count.set_label("%d von %d Zeichen gezeichnet. Fehlende Zeichen nimmt der Computer aus einer "
                             "normalen Schrift." % (n, len(fm.ALL_CHARS)))

    def _draw_preview(self, da, cr, w, h):
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        s = h / fm.UPM * 0.9
        total = self._sample_width()
        if total * s > w - 12:
            s = (w - 12) / total
        x = 6.0
        for ch in SAMPLE:
            strokes = self.project["glyphs"].get(ch)
            if ch == " ":
                x += fm.SPACE_WIDTH * s
                continue
            if not strokes:
                cr.set_source_rgb(0.6, 0.6, 0.65)
                cr.select_font_face("Sans")
                cr.set_font_size(fm.CAP_HEIGHT * s)
                cr.move_to(x, fm.ASCENT * s)
                cr.show_text(ch)
                x += cr.text_extents(ch).x_advance + 2
                continue
            xs = [p[0] for st in strokes for p in st]
            x0, x1 = min(xs), max(xs)
            cr.save()
            cr.translate(x - x0 * s + fm.SIDE_BEARING * s, 0)
            _draw_strokes(cr, strokes, self.project["width"], s)
            cr.restore()
            x += (x1 - x0 + 2 * fm.SIDE_BEARING) * s

    def _sample_width(self):
        """Width of the sample text in font units (drawn letters, else an estimate)."""
        total = 0.0
        for ch in SAMPLE:
            strokes = self.project["glyphs"].get(ch)
            if ch == " ":
                total += fm.SPACE_WIDTH
            elif strokes:
                xs = [p[0] for st in strokes for p in st]
                total += max(xs) - min(xs) + 2 * fm.SIDE_BEARING
            else:
                total += fm.CAP_HEIGHT * 0.6
        return total

    def _save(self):
        self._store_pad()
        if self.project["glyphs"]:
            fm.save_project(self.project)

    def _install(self):
        self._save()
        if not self.project["glyphs"]:
            self.toasts.add_toast(Adw.Toast(title="Zeichne zuerst ein paar Buchstaben"))
            return
        try:
            family = fm.install(self.project)
        except Exception as e:
            self.toasts.add_toast(Adw.Toast(title="Schrift konnte nicht erstellt werden: %s" % e))
            return
        self.on_installed(family)
        self.toasts.add_toast(Adw.Toast(title="„%s“ installiert – neue Textfelder nutzen sie jetzt" % family))

    def _export(self):
        self._save()
        if not self.project["glyphs"]:
            self.toasts.add_toast(Adw.Toast(title="Zeichne zuerst ein paar Buchstaben"))
            return
        dlg = Gtk.FileDialog(title="Schrift exportieren", initial_name=fm._slug(self.project["name"]) + ".ttf")

        def done(d, res):
            try:
                path = d.save_finish(res).get_path()
            except GLib.Error:
                return
            try:
                fm.build_font(self.project, path)
                self.toasts.add_toast(Adw.Toast(title="Schrift exportiert"))
            except Exception as e:
                self.toasts.add_toast(Adw.Toast(title="Export fehlgeschlagen: %s" % e))
        dlg.save(self.window, None, done)
