"""Dialogs: new notebook and paper template chooser."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, GObject, Gtk  # noqa: E402

from . import render  # noqa: E402
from .model import COVER_COLORS, PAGE_SIZES, PAPER_COLORS, Background, Document, Page  # noqa: E402

PAPERS = [("blank", "Blanko"), ("lined", "Liniert"), ("narrow", "Eng liniert"), ("grid", "Kariert"),
          ("dotted", "Gepunktet")]
PAPER_COLOR_NAMES = [("white", "Weiß"), ("yellow", "Gelblich"), ("gray", "Grau"), ("dark", "Dunkel")]
SIZES = [("a4", "A4 Hochformat"), ("a4-landscape", "A4 Querformat"), ("letter", "US Letter"), ("a5", "A5")]


class PaperChooser(Gtk.Box):
    """Grid of paper previews plus paper colour buttons."""

    def __init__(self, kind="lined", color=PAPER_COLORS["white"]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.kind = kind
        self.color = tuple(color)
        self._res = render.ResourceCache(Document())
        self.previews = []
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, min_children_per_line=3,
                           column_spacing=8, row_spacing=8, homogeneous=True)
        group = None
        for k, label in PAPERS:
            da = Gtk.DrawingArea(content_width=72, content_height=100)
            da.set_draw_func(self._draw_preview, k)
            self.previews.append(da)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            box.append(da)
            box.append(Gtk.Label(label=label, css_classes=["caption"]))
            b = Gtk.ToggleButton(child=box, css_classes=["flat", "wn-paper-choice"])
            if group:
                b.set_group(group)
            group = group or b
            b.set_active(k == kind)
            b.connect("toggled", self._on_kind, k)
            flow.append(b)
        self.append(flow)
        colors = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        group = None
        for name, label in PAPER_COLOR_NAMES:
            b = Gtk.ToggleButton(label=label, css_classes=["wn-small"])
            if group:
                b.set_group(group)
            group = group or b
            b.set_active(tuple(PAPER_COLORS[name]) == self.color)
            b.connect("toggled", self._on_color, PAPER_COLORS[name])
            colors.append(b)
        self.append(colors)

    def _on_kind(self, b, k):
        if b.get_active():
            self.kind = k

    def _on_color(self, b, c):
        if b.get_active():
            self.color = tuple(c)
            for da in self.previews:
                da.queue_draw()

    def _draw_preview(self, da, cr, w, h, kind):
        pw, ph = PAGE_SIZES["a4"]
        page = Page(pw, ph, Background(kind, self.color))
        s = min(w / pw, h / ph)
        cr.translate((w - pw * s) / 2, (h - ph * s) / 2)
        cr.scale(s, s)
        render.draw_background(cr, page, self._res)
        cr.rectangle(0, 0, pw, ph)
        cr.set_source_rgba(0, 0, 0, 0.25)
        cr.set_line_width(1 / s)
        cr.stroke()


class NewNotebookDialog(Adw.Dialog):
    def __init__(self, on_create):
        super().__init__(title="Neues Notizbuch", content_width=520)
        self.on_create = on_create
        self.cover = COVER_COLORS[0]

        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label="Abbrechen")
        cancel.connect("clicked", lambda b: self.close())
        hb.pack_start(cancel)
        create = Gtk.Button(label="Erstellen", css_classes=["suggested-action"])
        create.connect("clicked", self._create)
        hb.pack_end(create)
        tv.add_top_bar(hb)

        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup()
        self.title_row = Adw.EntryRow(title="Titel", text="Unbenanntes Notizbuch")
        self.title_row.connect("entry-activated", self._create)
        g.add(self.title_row)
        self.size_row = Adw.ComboRow(title="Format", model=Gtk.StringList.new([s[1] for s in SIZES]))
        g.add(self.size_row)
        self.wb_row = Adw.SwitchRow(title="Whiteboard",
                                    subtitle="Eine große Fläche, die beim Zeichnen am Rand mitwächst")
        self.wb_row.bind_property("active", self.size_row, "sensitive", GObject.BindingFlags.INVERT_BOOLEAN)
        g.add(self.wb_row)
        page.add(g)

        g = Adw.PreferencesGroup(title="Umschlag")
        covers = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=10,
                             min_children_per_line=5, column_spacing=6, row_spacing=6)
        group = None
        for c in COVER_COLORS:
            b = Gtk.ToggleButton(css_classes=["wn-cover-choice"])
            da = Gtk.DrawingArea(content_width=30, content_height=40)
            da.set_draw_func(self._draw_cover, c)
            b.set_child(da)
            if group:
                b.set_group(group)
            group = group or b
            b.set_active(c == self.cover)
            b.connect("toggled", lambda b, c=c: b.get_active() and setattr(self, "cover", c))
            covers.append(b)
        g.add(covers)
        page.add(g)

        g = Adw.PreferencesGroup(title="Papier")
        self.paper = PaperChooser()
        g.add(self.paper)
        page.add(g)
        tv.set_content(page)
        self.set_child(tv)
        self.title_row.grab_focus()

    @staticmethod
    def _draw_cover(da, cr, w, h, color):
        from gi.repository import Gdk
        rgba = Gdk.RGBA()
        rgba.parse(color)
        cr.rectangle(2, 2, w - 4, h - 4)
        cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, 1)
        cr.fill()
        cr.rectangle(2, 2, 5, h - 4)
        cr.set_source_rgba(0, 0, 0, 0.2)
        cr.fill()

    def _create(self, *a):
        title = self.title_row.get_text().strip() or "Unbenanntes Notizbuch"
        size = SIZES[self.size_row.get_selected()][0]
        self.close()
        self.on_create(title, size, self.paper.kind, self.paper.color, self.cover, self.wb_row.get_active())


class PaperDialog(Adw.Dialog):
    def __init__(self, kind, color, on_apply):
        super().__init__(title="Papiervorlage", content_width=480)
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        tv.add_top_bar(hb)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=12, margin_bottom=18,
                      margin_start=18, margin_end=18)
        chooser = PaperChooser(kind, color)
        box.append(chooser)
        buttons = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        one = Gtk.Button(label="Diese Seite")
        allp = Gtk.Button(label="Alle Seiten", css_classes=["suggested-action"])
        one.connect("clicked", lambda b: (on_apply(chooser.kind, chooser.color, False), self.close()))
        allp.connect("clicked", lambda b: (on_apply(chooser.kind, chooser.color, True), self.close()))
        buttons.append(one)
        buttons.append(allp)
        box.append(buttons)
        tv.set_content(box)
        self.set_child(tv)


FORMULA_SNIPPETS = [(r"\frac{a}{b}", "Bruch"), (r"\sqrt{x}", "Wurzel"), (r"x^{2}", "Hochzahl"),
                    (r"x_{i}", "Index"), (r"\sum_{i=1}^{n}", "Summe"), (r"\int_{a}^{b}", "Integral"),
                    (r"\vec{v}", "Vektor"), (r"\cdot", "Punkt"), (r"\Delta", "Delta"), (r"\omega", "omega"),
                    (r"\mu", "mu"), (r"\varepsilon", "epsilon"), (r"\approx", "ungefähr"), (r"\leq", "kleiner gleich")]
PREVIEW_SIZE = 24.0  # preview font size in canvas units
FORMULA_HELP = "LaTeX-Schreibweise, z. B. \\vec{F} = m \\cdot \\vec{a}  ·  Zeilenumbruch mit \\\\"


class FormulaDialog(Adw.Dialog):
    """Type a LaTeX formula with a live preview; ``on_apply(tex)`` receives the source."""

    def __init__(self, tex, on_apply, title="Formel einfügen", button="Einfügen"):
        super().__init__(title=title, content_width=520, content_height=600)
        self.on_apply = on_apply
        self._timer = 0
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        self.apply_btn = Gtk.Button(label=button, css_classes=["suggested-action"])
        self.apply_btn.connect("clicked", self._apply)
        hb.pack_end(self.apply_btn)
        tv.add_top_bar(hb)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=12, margin_bottom=18,
                      margin_start=18, margin_end=18)
        self.buffer = Gtk.TextBuffer()
        self.buffer.set_text(tex or "")
        self.buffer.connect("changed", self._on_changed)
        view = Gtk.TextView(buffer=self.buffer, wrap_mode=Gtk.WrapMode.WORD_CHAR, css_classes=["monospace"],
                            top_margin=6, bottom_margin=6, left_margin=8, right_margin=8)
        scroll = Gtk.ScrolledWindow(child=view, min_content_height=90, hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.add_css_class("card")
        box.append(scroll)
        box.append(Gtk.Label(label=FORMULA_HELP, css_classes=["dim-label", "caption"], halign=Gtk.Align.START,
                             wrap=True, xalign=0))
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=7, column_spacing=4,
                           row_spacing=4, homogeneous=False)
        for snippet, label in FORMULA_SNIPPETS:
            b = Gtk.Button(label=label, tooltip_text=snippet, css_classes=["flat", "wn-small"])
            b.connect("clicked", lambda b, t=snippet: self.buffer.insert_at_cursor(t, -1))
            flow.append(b)
        box.append(flow)
        preview_frame = Gtk.Frame()
        self.preview_box = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, margin_top=12,
                                   margin_bottom=12, margin_start=12, margin_end=12)
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=False)
        self.preview_box.append(self.picture)
        self.error = Gtk.Label(css_classes=["error"], visible=False)
        self.preview_box.append(self.error)
        preview_frame.set_child(self.preview_box)
        pv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, vexpand=True)
        pv.append(Gtk.Label(label="Vorschau", css_classes=["heading"], halign=Gtk.Align.START))
        pv.append(preview_frame)
        box.append(pv)
        tv.set_content(box)
        self.set_child(tv)
        self._render()
        view.grab_focus()

    def tex(self):
        start, end = self.buffer.get_bounds()
        return self.buffer.get_text(start, end, False).strip()

    def _on_changed(self, *a):
        if self._timer:
            GLib.source_remove(self._timer)
        self._timer = GLib.timeout_add(250, self._render_later)

    def _render_later(self):
        self._timer = 0
        self._render()
        return False

    def _render(self):
        from . import mathrender
        tex = self.tex()
        self.apply_btn.set_sensitive(bool(tex))
        if not tex:
            self.picture.set_paintable(None)
            self.error.set_label("Bitte eine Formel eingeben")
            self.error.set_visible(True)
            return
        try:
            data, _, _ = mathrender.png(tex, size=PREVIEW_SIZE, scale=2.0)
            self.picture.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)))
            self.error.set_visible(False)
        except Exception as e:  # matplotlib missing or the formula is unusable
            self.picture.set_paintable(None)
            self.error.set_label("Vorschau nicht möglich: %s" % e)
            self.error.set_visible(True)

    def _apply(self, *a):
        tex = self.tex()
        if tex:
            self.on_apply(tex)
            self.close()


class StudySheetDialog(Adw.Dialog):
    """Choose the AI provider, model and key, then ``on_start(cfg, key)`` runs the job."""

    def __init__(self, title, cfg, has_key, on_start, dialog_title="Lernzettel mit KI", description=None):
        from . import ai
        super().__init__(title=dialog_title, content_width=480, content_height=640)
        self.on_start = on_start
        self.has_key = has_key  # provider name -> bool, is a key already stored?
        tv = Adw.ToolbarView()
        tv.add_top_bar(Adw.HeaderBar())
        page = Adw.PreferencesPage()
        page.add(Adw.PreferencesGroup(
            description=description or
            "„%s“ wird an den gewählten Dienst gesendet, damit daraus ein Lernzettel mit "
            "Überschriften und Formeln entsteht. Mit Ollama bleibt alles auf diesem Rechner. "
            "Der Lernzettel wird als neues Notizbuch angelegt." % title))
        prov = Adw.PreferencesGroup(title="Anbieter")
        self.keys = list(ai.PROVIDERS)
        self.provider = Adw.ComboRow(title="Dienst", model=Gtk.StringList.new(
            [ai.PROVIDERS[k]["label"] for k in self.keys]))
        self.provider.set_selected(self.keys.index(cfg.provider) if cfg.provider in self.keys else 0)
        self.provider.connect("notify::selected", self._on_provider)
        prov.add(self.provider)
        self.url = Adw.EntryRow(title="Server-Adresse")
        self.model = Adw.EntryRow(title="Modell")
        prov.add(self.url)
        prov.add(self.model)
        page.add(prov)
        self.key_group = Adw.PreferencesGroup(title="Zugang")
        self.key_row = Adw.PasswordEntryRow(title="API-Schlüssel")
        self.key_group.add(self.key_row)
        self.key_info = Adw.ActionRow(title="API-Schlüssel", subtitle="Gespeichert – wird verwendet")
        self.key_group.add(self.key_info)
        page.add(self.key_group)
        opts = Adw.PreferencesGroup(title="Inhalt")
        self.images = Adw.SwitchRow(title="Handschrift als Bild senden",
                                    subtitle="Nötig, damit handgeschriebene Seiten gelesen werden. Das Modell "
                                             "muss Bilder verstehen (bei Ollama z. B. ein Vision-Modell).",
                                    active=cfg.images)
        opts.add(self.images)
        page.add(opts)
        tv.set_content(page)
        go = Gtk.Button(label="Lernzettel erstellen", css_classes=["suggested-action", "pill"],
                        halign=Gtk.Align.CENTER, margin_top=12, margin_bottom=12)
        go.connect("clicked", self._start)
        box = Adw.PreferencesGroup()
        box.add(go)
        page.add(box)
        self.set_child(tv)
        self._fill(cfg)

    def _current(self):
        return self.keys[self.provider.get_selected()]

    def _fill(self, cfg):
        from . import ai
        name = self._current()
        defaults = ai.PROVIDERS[name]
        self.url.set_text(cfg.base_url if cfg.provider == name and cfg.base_url else defaults["url"])
        self.model.set_text(cfg.model if cfg.provider == name and cfg.model else defaults["model"])
        stored = self.has_key.get(name, False)
        self.key_group.set_visible(defaults["key"])
        self.key_row.set_visible(defaults["key"] and not stored)
        self.key_info.set_visible(defaults["key"] and stored)

    def _on_provider(self, *a):
        from . import ai
        self._fill(ai.Config(provider=self._current()))

    def _start(self, *a):
        from . import ai
        name = self._current()
        cfg = ai.Config(provider=name, base_url=self.url.get_text().strip(), model=self.model.get_text().strip(),
                        images=self.images.get_active())
        key = self.key_row.get_text().strip() if self.key_row.get_visible() else None
        self.close()
        self.on_start(cfg, key or None)


class CollabDialog(Adw.Dialog):
    """Start/stop sharing a notebook through a web link and show the link."""

    def __init__(self, editor):
        from . import settings
        super().__init__(title="Zusammen bearbeiten", content_width=520)
        self.editor = editor
        tv = Adw.ToolbarView()
        tv.add_top_bar(Adw.HeaderBar())
        page = Adw.PreferencesPage()
        intro = Adw.PreferencesGroup(
            description="Wer den Link hat, kann das Heft im Browser ansehen und darauf schreiben – mit Stift, "
                        "Finger oder Maus, auch auf Handy und Tablet. Änderungen erscheinen sofort bei allen. "
                        "Der Link funktioniert im selben Netzwerk (WLAN). Über das Internet geht es mit einer "
                        "öffentlichen Adresse in den Einstellungen (z. B. eigener Server oder Tunnel).")
        page.add(intro)
        g = Adw.PreferencesGroup(title="Link")
        self.switch = Adw.SwitchRow(title="Heft freigeben", subtitle="Endet, wenn du das Heft schließt")
        g.add(self.switch)
        self.link_row = Adw.ActionRow(title="Link", subtitle_selectable=True)
        self.link_row.add_css_class("property")
        copy = Gtk.Button(icon_name="edit-copy-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"],
                          tooltip_text="Link kopieren")
        copy.connect("clicked", lambda b: self._copy())
        self.link_row.add_suffix(copy)
        opener = Gtk.Button(icon_name="web-browser-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"],
                            tooltip_text="Im Browser öffnen")
        opener.connect("clicked", lambda b: self._open())
        self.link_row.add_suffix(opener)
        g.add(self.link_row)
        self.status_row = Adw.ActionRow(title="Status")
        g.add(self.status_row)
        page.add(g)
        srv = Adw.PreferencesGroup(title="Über einen Server")
        cfg = settings.get("collab")
        self.public = Adw.EntryRow(title="Öffentliche Adresse (leer = nur im Heimnetz)",
                                   text=cfg.get("public_url") or "", show_apply_button=True)
        self.public.connect("apply", self._on_public)
        srv.add(self.public)
        self.port = Adw.SpinRow.new_with_range(1024, 65535, 1)
        self.port.set_title("Port")
        self.port.set_value(int(cfg.get("port") or 8765))
        self.port.connect("notify::value", lambda r, *a: settings.put("collab", "port", int(r.get_value())))
        srv.add(self.port)
        page.add(srv)
        tv.set_content(page)
        self.toasts = Adw.ToastOverlay(child=tv)
        self.set_child(self.toasts)
        self.switch.set_active(editor.collab is not None)
        self.switch.connect("notify::active", self._on_switch)
        self._update()

    def _on_switch(self, row, *a):
        if row.get_active():
            try:
                session = self.editor.start_collab()
                session.on_status = lambda text: self.status_row.set_subtitle(text)
            except OSError as e:
                self.toasts.add_toast(Adw.Toast(title="Freigabe nicht möglich: %s" % e))
                row.set_active(False)
        else:
            self.editor.stop_collab()
        self._update()

    def _on_public(self, row):
        from . import settings
        settings.put("collab", "public_url", row.get_text().strip())
        self._update()

    def _update(self):
        s = self.editor.collab
        self.link_row.set_sensitive(s is not None)
        self.link_row.set_subtitle(s.url() if s else "Nicht freigegeben")
        self.status_row.set_subtitle(s.status_text() if s else "–")
        self.port.set_sensitive(s is None)

    def _copy(self):
        if self.editor.collab:
            self.get_clipboard().set(self.editor.collab.url())
            self.toasts.add_toast(Adw.Toast(title="Link kopiert"))

    def _open(self):
        if self.editor.collab:
            Gtk.UriLauncher(uri=self.editor.collab.local_url()).launch(self.editor.window, None, None, None)
