# Code ändern & erweitern — WellNotes

Diese Anleitung zeigt, wie typische Erweiterungen am WellNotes-Code vorgenommen werden. Alle Dateien liegen unter `wellnotes/` (Linux) bzw. `mobile/lib/` (Android).

## 0. Vorbereitung

```bash
git clone https://github.com/bonbon08/wellnotes.git
cd wellnotes
./bin/wellnotes          # direkt aus dem Quellbaum starten
# oder
WELLNOTES_LIBRARY=/tmp/testlib ./bin/wellnotes   # Test-Bibliothek
```

Tests vor Änderungen ausführen:
```bash
gtk4-broadwayd :7 &
GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_tools.py
```

---

## 1. Neues Werkzeug hinzufügen

Beispiel: Ein „Linien“-Werkzeug, das nur gerade Linien zeichnet.

### 1.1 `wellnotes/canvas.py` — `Tools`-Klasse

```python
self.line_color = (0.08, 0.08, 0.1, 1.0)
self.line_width = 2.4
```

### 1.2 `wellnotes/editor.py` — Werkzeugleiste

In `_build_toolbar()` einen Button hinzufügen:

```python
("line", "wn-line-symbolic", "Linie"),
```

Und in `_color_width_options()` oder einem neuen Block die Optionen (Farbe, Stärke) bereitstellen.

### 1.3 `wellnotes/editor.py` — Aktionen und Tastenkürzel

In `_install_actions()`:

```python
add("tool-line", lambda: self._select_tool("line"))
```

In der Shortcut-Liste:

```python
("n", "tool-line"),
```

### 1.4 `wellnotes/canvas.py` — Interaktion

In `_on_drag_begin()` einen neuen Modus `"line"` behandeln (ähnlich wie `"shape"`: zwei Punkte, Start und Ende).

In `_finish_ink()` für `mode == "line"` einen `Stroke` mit zwei Punkten erstellen.

In `_live_stroke()` die Farbe/Stärke für `"line"` zurückgeben.

### 1.5 `wellnotes/editor.py` — `_select_tool`

Der Button-Name muss mit dem `name`-Parameter in `_on_tool_toggled` übereinstimmen.

---

## 2. Neues Papier / Hintergrund hinzufügen

Beispiel: „Kariert rot“ als neue Hintergrund-Art.

### 2.1 `wellnotes/model.py`

In `Background.__init__` den neuen `kind` akzeptieren (keine Code-Änderung nötig, `kind` ist ein freier String).

In `render.paper_lines()` oder `render.draw_background()` den neuen `kind`-Zweig ergänzen:

```python
elif bg.kind == "grid-red":
    # Raster zeichnen
```

### 2.2 `wellnotes/dialogs.py` — `PaperChooser`

In `PAPERS` den neuen Eintrag hinzufügen:

```python
PAPERS = [("blank", "Blanko"), ("lined", "Liniert"), ..., ("grid-red", "Kariert rot")]
```

Der `_draw_preview` rendert automatisch über `render.draw_background`.

### 2.3 `wellnotes/render.py` — `draw_background`

Neuen `elif bg.kind == "..."`-Zweig hinzufügen (Linien, Punkte, Raster, eigene Zeichnung).

---

## 3. Neues Element hinzufügen

Beispiel: Ein „Form“-Element (Rechteck mit Füllfarbe), das sich von einem einfachen Strich unterscheidet.

### 3.1 `wellnotes/model.py`

Neue Klasse anlegen:

```python
class Shape:
    kind = "shape"
    def __init__(self, x, y, w, h, fill, stroke, eid=None):
        self.id = eid or new_id()
        self.x, self.y, self.w, self.h = x, y, w, h
        self.fill = fill
        self.stroke = stroke

    def bbox(self):
        return (self.x, self.y, self.x + self.w, self.y + self.h)

    def transformed(self, fn, scale=1.0):
        x, y = fn(self.x, self.y)
        return Shape(x, y, self.w * scale, self.h * scale, self.fill, self.stroke)

    def recolored(self, color):
        return self  # oder neue Farbe

    def to_json(self):
        return {"kind": "shape", "id": self.id, "x": self.x, "y": self.y,
                "w": self.w, "h": self.h, "fill": list(self.fill), "stroke": list(self.stroke)}

    @classmethod
    def from_json(cls, d):
        return cls(d["x"], d["y"], d["w"], d["h"], tuple(d["fill"]), tuple(d["stroke"]), d.get("id"))
```

In `ELEMENT_TYPES` registrieren:

```python
ELEMENT_TYPES = {"stroke": Stroke, "image": Image, "text": Text, "shape": Shape}
```

### 3.2 `wellnotes/render.py` — `draw_element`

```python
def draw_element(cr, el, res):
    if el.kind == "shape":
        cr.rectangle(el.x, el.y, el.w, el.h)
        cr.set_source_rgba(*el.fill)
        cr.fill_preserve()
        cr.set_source_rgba(*el.stroke)
        cr.stroke()
    elif ...
```

### 3.3 `wellnotes/canvas.py`

- Auswahl funktioniert automatisch über `bbox()`.
- Für Verschieben/Skalieren/Umfärben: `replace_elements()` arbeitet generisch über Element-IDs.
- Falls das Element im Live-Modus gezeichnet werden soll: In `_finish_ink` das Element erstellen und via `add_elements()` committen.

### 3.4 `wellnotes/goodnotes.py` + `fileformat.py`

Für den GoodNotes-Export den neuen Typ in `write_goodnotes` / `save` behandeln (z. B. als Bild rendern oder neues Protobuf-Feld). Für den Import in `read_goodnotes` / `from_goodnotes` den neuen Record-Typ parsen.

---

## 4. Neues Sync-Backend hinzufügen

Beispiel: Ein Dropbox-Backend.

### 4.1 `wellnotes/sync.py`

Neue Klasse:

```python
class DropboxBackend:
    name = "Dropbox"
    
    def __init__(self, token, folder):
        ...
    
    def list(self):
        return {rel: version}
    
    def download(self, rel, dest):
        ...
    
    def upload(self, rel, src):
        ...
        return version
    
    def delete(self, rel):
        ...
```

### 4.2 `make_backend()`

```python
if p == "dropbox":
    return DropboxBackend(settings.lookup_secret("dropbox", "token"), cfg.get("dropbox_folder", "WellNotes"))
```

### 4.3 `backend_key()`

```python
if p == "dropbox":
    return "db:%s" % cfg.get("dropbox_folder")
```

### 4.4 `wellnotes/settings.py` — `DEFAULTS`

```python
"sync": {
    "provider": "none",
    ...
    "dropbox_folder": "WellNotes",
}
```

### 4.5 `wellnotes/prefs.py` — `PROVIDERS` und UI-Gruppe

```python
PROVIDERS = [("none", "Aus"), ("nextcloud", "Nextcloud / WebDAV"), ("gdrive", "Google Drive"),
             ("folder", "Ordner"), ("dropbox", "Dropbox")]
```

Eine neue `PreferencesGroup` für Dropbox-Einstellungen (Token, Ordner) hinzufügen und in `_update_visibility()` steuern.

---

## 5. Neues Dateiformat / Export-Ziel

Beispiel: Export als reines PNG (jeder Seite ein Bild).

### 5.1 `wellnotes/editor.py`

Neue Action:

```python
add("export-png", self.export_png)
```

Menü-Eintrag in `_build_header()`:

```python
sec.append("Als PNG exportieren…", "ed.export-png")
```

### 5.2 Export-Funktion

```python
def export_png(self):
    dlg = Gtk.FileDialog(title="Als PNG exportieren", initial_name=self.doc.title + ".png")
    def done(d, res):
        try:
            file = d.save_finish(res)
        except GLib.Error:
            return
        try:
            render.export_png_page(self.doc.pages[0], self.canvas.res, file.get_path())
            self.toast("PNG exportiert")
        except Exception as e:
            self.toast("Export fehlgeschlagen: %s" % e)
    dlg.save(self.window, None, done)
```

### 5.3 `wellnotes/render.py`

```python
def export_png(page, res, path):
    surf = page_surface(page, res, 1.0)
    surf.write_to_png(path)
```

---

## 6. Release durchführen

Siehe `docs/entwicklung.md` Abschnitt „Release“:

1. Version erhöhen in:
   - `wellnotes/__init__.py` (`__version__`)
   - `packaging/arch/PKGBUILD` (`pkgver`)
   - `data/*.metainfo.xml`
2. `CHANGELOG.md` ergänzen.
3. `git tag vX.Y.Z && git push --tags`
4. GitHub-Release anlegen: `gh release create vX.Y.Z`
5. Prüfsumme aktualisieren: `cd packaging/arch && updpkgsums` (oder `makepkg -g`), dann `makepkg --printsrcinfo > .SRCINFO`

---

## 7. Pakete bauen

### Python-Wheel

```bash
python -m build --wheel --no-isolation
```

### Arch Linux (PKGBUILD)

```bash
cd packaging/arch
makepkg -si
```

### Android APK

```bash
cd mobile
JAVA_HOME=/usr/lib/jvm/java-21-openjdk flutter build apk --release --split-per-abi
```

---

## 8. Code-Style & Konventionen

- **Keine Kommentare** im Code (außer Docstrings am Modul- und Klassenanfang).
- **Einfache Anführungszeichen** für Strings, außer wenn der String selbst Apostrophe enthält.
- **Prozent-Formatierung** (`"… %s" % x`) statt f-Strings (Codebase-Konvention).
- **Docstrings** am Anfang jeder Datei (einzeilig, beschreibt den Zweck).
- **`# noqa: E402`** nach `gi`-Imports (wegen `gi.require_version` vor den eigentlichen Imports).
- **Deutsche UI-Texte** (die App ist auf Deutsch).
- **GPL-3.0-or-later** Lizenz.

---

## 9. Häufige Fehlerquellen

| Problem | Ursache | Lösung |
|---------|---------|--------|
| Strich wird nicht gespeichert | `doc.commit()` vergessen | In `add_elements()` / `replace_elements()` immer `begin()` + `commit()` aufrufen |
| Canvas zeigt nichts nach Änderung | `invalidate()` vergessen | Nach Modell-Änderung `canvas.invalidate(page)` oder `canvas.queue_draw()` aufrufen |
| Render-Thread stürzt ab | Poppler-Objekt geteilt | Jeder Render-Thread braucht eigene `ResourceCache`-Instanz |
| Speicher steigt bei vielen Seiten | `_evict()` nicht greifen | Caches nur für sichtbare Seiten +/− 2 behalten |
| Undo funktioniert nicht | `begin()` ohne `commit()` | Jedes `begin()` braucht ein entsprechendes `commit()` |
| `.goodnotes` wird von GoodNotes nicht gelesen | `gn_signature` fehlt oder passt nicht | `fileformat.save()` setzt die Signatur automatisch; nicht manuell ändern |

---

## 10. Debugging

### Anwendung im Terminal starten

```bash
./bin/wellnotes
```

Fehlerausgaben (z. B. Render-Fehler aus dem Render-Thread) erscheinen dort.

### Sync-Zustand untersuchen

Datei `.wellnotes-sync.json` im Bibliotheksordner öffnen — zeigt den letzten bekannten Stand aller Dateien.

### Render-Cache leeren

In `canvas.py`: `canvas.invalidate()` rendert alle sichtbaren Seiten neu.

### Einstellungen zurücksetzen

```bash
rm ~/.config/wellnotes/settings.json
```

---

## 11. Wo finde ich was? (Schnellindex)

| Aufgabe | Datei |
|---------|-------|
| Anwendung starten | `app.py` / `bin/wellnotes` |
| Neues Werkzeug | `canvas.py`, `editor.py` |
| Neues Papier | `render.py`, `model.py`, `dialogs.py` |
| Neues Element | `model.py`, `render.py`, `canvas.py`, `goodnotes.py`, `fileformat.py` |
| Neues Sync-Backend | `sync.py`, `settings.py`, `prefs.py` |
| Neuer Export | `editor.py`, `render.py` |
| Rendering optimieren | `render.py`, `canvas.py` |
| Tests schreiben/hinzufügen | `tests/*.py`, `tests/harness.py` |
| Release / Version | `__init__.py`, `packaging/arch/PKGBUILD`, `CHANGELOG.md` |
| Android-App | `mobile/lib/` |
