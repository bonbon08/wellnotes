"""Flashcards (Lernkarten): stored in the notebook, learnt with a simple Leitner box system."""

import random
import time

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

from .model import new_id  # noqa: E402

# Days until a card in box n comes up again (box 1 = today).
INTERVALS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 21}
DAY = 86400


def new_card(front="", back="", image=None):
    return {"id": new_id(), "front": front, "back": back, "image": image, "box": 1, "due": 0.0}


def is_due(card, now=None):
    return card.get("due", 0) <= (now or time.time())


def due_cards(cards, now=None):
    return [c for c in cards if is_due(c, now)]


def answer(card, knew, now=None):
    """Move a card one box up (known) or back to box 1 (not known) and set its next date."""
    now = now or time.time()
    box = min(5, card.get("box", 1) + 1) if knew else 1
    card["box"] = box
    # Box 1 cards come back in the same session; others at the start of their day.
    card["due"] = now if box == 1 else now + INTERVALS[box] * DAY - 3600
    return card


def _texture(data):
    try:
        return Gdk.Texture.new_from_bytes(GLib.Bytes.new(data))
    except GLib.Error:
        return None


class CardsDialog(Adw.Dialog):
    """List, edit and learn the flashcards of one notebook.  ``on_change()`` is called after edits."""

    def __init__(self, doc, on_change, on_ai=None):
        super().__init__(title="Lernkarten", content_width=540, content_height=560)
        self.doc = doc
        self.on_change = on_change
        self.on_ai = on_ai
        self.nav = Adw.NavigationView()
        self.list_page = self._build_list_page()
        self.nav.add(self.list_page)
        self.toasts = Adw.ToastOverlay(child=self.nav)
        self.set_child(self.toasts)
        self._refresh()

    # ------------------------------------------------------------------
    # list

    def _build_list_page(self):
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text="Neue Karte")
        add.connect("clicked", lambda b: self.edit(None))
        hb.pack_start(add)
        if self.on_ai:
            ai = Gtk.Button(label="Mit KI…", tooltip_text="Lernkarten aus dem Heft mit KI erstellen")
            ai.connect("clicked", lambda b: self.on_ai(self))
            hb.pack_start(ai)
        self.learn_btn = Gtk.Button(css_classes=["suggested-action"])
        self.learn_btn.connect("clicked", lambda b: self.learn())
        hb.pack_end(self.learn_btn)
        tv.add_top_bar(hb)
        self.listbox = Gtk.ListBox(css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE)
        self.empty = Adw.StatusPage(icon_name="view-paged-symbolic", title="Noch keine Lernkarten",
                                    description="Lege mit + eine Karte an, markiere etwas mit dem Lasso und "
                                                "wähle „Lernkarte“, oder lass die KI Karten erstellen.")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=12, margin_bottom=12, margin_start=12,
                      margin_end=12)
        box.append(self.listbox)
        self.stack = Gtk.Stack()
        self.stack.add_named(Gtk.ScrolledWindow(child=box, vexpand=True), "list")
        self.stack.add_named(self.empty, "empty")
        tv.set_content(self.stack)
        return Adw.NavigationPage(child=tv, title="Lernkarten")

    def _refresh(self):
        while (row := self.listbox.get_row_at_index(0)) is not None:
            self.listbox.remove(row)
        for card in self.doc.cards:
            title = GLib.markup_escape_text(card.get("front") or ("(Bild)" if card.get("image") else "(leer)"))
            sub = GLib.markup_escape_text(card.get("back") or "")
            row = Adw.ActionRow(title=title, subtitle=sub, activatable=True)
            row.set_title_lines(2)
            row.set_subtitle_lines(2)
            badge = Gtk.Label(label="Fach %d" % card.get("box", 1), css_classes=["caption", "dim-label"],
                              valign=Gtk.Align.CENTER)
            row.add_suffix(badge)
            delete = Gtk.Button(icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"],
                                tooltip_text="Karte löschen")
            delete.connect("clicked", lambda b, c=card: self._delete(c))
            row.add_suffix(delete)
            row.connect("activated", lambda r, c=card: self.edit(c))
            self.listbox.append(row)
        due = len(due_cards(self.doc.cards))
        self.learn_btn.set_label("Lernen (%d)" % due if due else "Lernen")
        self.learn_btn.set_sensitive(bool(self.doc.cards))
        self.stack.set_visible_child_name("list" if self.doc.cards else "empty")

    def _delete(self, card):
        self.doc.cards.remove(card)
        self.on_change()
        self._refresh()

    def add_cards(self, cards):
        self.doc.cards.extend(new_card(c["front"], c["back"]) for c in cards)
        self.on_change()
        self._refresh()
        self.toasts.add_toast(Adw.Toast(title="%d Lernkarten hinzugefügt" % len(cards)))

    # ------------------------------------------------------------------
    # edit

    def edit(self, card, image=None):
        """Edit ``card`` or create a new one (optionally with a picture as the front)."""
        is_new = card is None
        card = card or new_card(image=image)
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        save = Gtk.Button(label="Speichern", css_classes=["suggested-action"])
        hb.pack_end(save)
        tv.add_top_bar(hb)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=12, margin_bottom=18,
                      margin_start=18, margin_end=18)
        if card.get("image") and card["image"] in self.doc.attachments:
            tex = _texture(self.doc.attachments[card["image"]])
            if tex:
                pic = Gtk.Picture(paintable=tex, content_fit=Gtk.ContentFit.CONTAIN, height_request=160,
                                  css_classes=["wn-card-image"])
                box.append(pic)
        views = []
        for label, text in (("Vorderseite (Frage)", card.get("front", "")), ("Rückseite (Antwort)",
                                                                             card.get("back", ""))):
            box.append(Gtk.Label(label=label, xalign=0, css_classes=["heading"]))
            buf = Gtk.TextBuffer()
            buf.set_text(text)
            view = Gtk.TextView(buffer=buf, wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=8, bottom_margin=8,
                                left_margin=8, right_margin=8, css_classes=["card"])
            box.append(Gtk.ScrolledWindow(child=view, min_content_height=110,
                                          hscrollbar_policy=Gtk.PolicyType.NEVER))
            views.append(buf)
        tv.set_content(Gtk.ScrolledWindow(child=box, vexpand=True))
        page = Adw.NavigationPage(child=tv, title="Neue Karte" if is_new else "Karte bearbeiten")

        def text(buf):
            return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()

        def do_save(b):
            card["front"], card["back"] = text(views[0]), text(views[1])
            if not (card["front"] or card.get("image")):
                self.toasts.add_toast(Adw.Toast(title="Die Vorderseite ist leer"))
                return
            if is_new:
                self.doc.cards.append(card)
            self.on_change()
            self._refresh()
            self.nav.pop_to_page(self.list_page)
        save.connect("clicked", do_save)
        self.nav.push(page)
        return page

    # ------------------------------------------------------------------
    # learn

    def learn(self):
        queue = due_cards(self.doc.cards) or list(self.doc.cards)
        random.shuffle(queue)
        if not queue:
            return
        self._queue = queue
        self._known = 0
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        self.progress = Gtk.Label(css_classes=["dim-label", "numeric"])
        hb.pack_end(self.progress)
        tv.add_top_bar(hb)
        self.card_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=18,
                                margin_bottom=18, margin_start=24, margin_end=24, valign=Gtk.Align.CENTER,
                                vexpand=True)
        tv.set_content(Gtk.ScrolledWindow(child=self.card_box, vexpand=True))
        self.nav.push(Adw.NavigationPage(child=tv, title="Lernen"))
        self._show_card(False)

    def _clear_card_box(self):
        while (child := self.card_box.get_first_child()) is not None:
            self.card_box.remove(child)

    def _show_card(self, revealed):
        self._clear_card_box()
        if not self._queue:
            done = Adw.StatusPage(icon_name="object-select-symbolic", title="Geschafft!",
                                  description="%d Karten gewusst. Die nächsten sind dran, wenn sie fällig "
                                              "werden." % self._known)
            back = Gtk.Button(label="Zur Übersicht", halign=Gtk.Align.CENTER, css_classes=["pill"])
            back.connect("clicked", lambda b: self.nav.pop_to_page(self.list_page))
            done.set_child(back)
            self.card_box.append(done)
            self.progress.set_label("")
            self._refresh()
            return
        card = self._queue[0]
        self.progress.set_label("noch %d" % len(self._queue))
        front = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, css_classes=["card", "wn-flashcard"])
        if card.get("image") and card["image"] in self.doc.attachments:
            tex = _texture(self.doc.attachments[card["image"]])
            if tex:
                front.append(Gtk.Picture(paintable=tex, content_fit=Gtk.ContentFit.CONTAIN, height_request=200))
        if card.get("front"):
            front.append(Gtk.Label(label=card["front"], wrap=True, justify=Gtk.Justification.CENTER,
                                   css_classes=["title-3"]))
        self.card_box.append(front)
        if not revealed:
            show = Gtk.Button(label="Antwort zeigen", halign=Gtk.Align.CENTER, css_classes=["pill", "suggested-action"])
            show.connect("clicked", lambda b: self._show_card(True))
            self.card_box.append(show)
            GLib.idle_add(show.grab_focus)
            return
        back = Gtk.Label(label=card.get("back") or "(keine Antwort hinterlegt)", wrap=True,
                         justify=Gtk.Justification.CENTER, css_classes=["card", "wn-flashcard", "title-4"])
        self.card_box.append(back)
        row = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        again = Gtk.Button(label="Nochmal", css_classes=["pill", "destructive-action"])
        knew = Gtk.Button(label="Gewusst", css_classes=["pill", "suggested-action"])
        again.connect("clicked", lambda b: self._answer(False))
        knew.connect("clicked", lambda b: self._answer(True))
        row.append(again)
        row.append(knew)
        self.card_box.append(row)

    def _answer(self, knew):
        card = self._queue.pop(0)
        answer(card, knew)
        if knew:
            self._known += 1
        else:
            self._queue.append(card)  # comes back at the end of this session
        self.on_change()
        self._show_card(False)
