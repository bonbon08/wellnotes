# Testen — WellNotes

## 1. Test-Typen

| Typ | Werkzeug | Abdeckung |
|-----|----------|-----------|
| UI-Tests (Linux) | `tests/harness.py` + GTK Broadway | Werkzeuge, Undo/Redo, Seiten, Speichern, Eingabe, Performance |
| Core-Tests (Linux) | `python3 tests/test_core.py` | PDF-Import/-Speichern, GoodNotes-Vorlagen, Formeln als Bild, KI-Lernzettel (mit Fake-Transport) |
| Sync-Tests | `sync.run_sync` direkt | Zwei-Wege-Abgleich, Konflikte, Backends |
| Flutter-Tests (Android) | `flutter test` | Datenmodell, Format, Mobile-Logik |
| Integrationstests (Android) | `flutter test integration_test/` | LaTeX, Markdown, Zeichnen, Text auf Linien, Autosave |

## 2. UI-Tests unter Linux (Broadway)

Die Tests laufen **kopfzeilenlos** mit dem GTK Broadway-Backend (kein echter X11/Wayland-Server nötig).

### Voraussetzungen

```bash
# Arch
sudo pacman -S gtk4 broadway-wayland  # oder gtk4-broadwayd

# Debian/Ubuntu
sudo apt install gir1.2-gtk-4.0 broadwayd
```

### Ausführung

```bash
# 1. Broadway-Server starten (Display :7)
gtk4-broadwayd :7 &

# 2. Test-Bibliothek anlegen
mkdir -p /tmp/wn-test

# 3. Tests ausführen
GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_tools.py

GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_features.py

GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_formula.py

GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_ideas.py   # Seitenleiste, MD, Lernkarten, Web-Link, Whiteboard, .wellnotes

# Ohne Anzeige: Kern-Tests
python3 tests/test_core.py
python3 tests/test_ideas.py   # Schrift-Ersteller, Lernkarten-KI, .wellnotes, Office-Import
```

### Exit-Code

- `0` — alle Tests erfolgreich
- `1` — mindestens ein Fehler

### Screenshots

Jeder `shot(name)`-Aufruf in einem Test speichert ein PNG unter `$WELLNOTES_SHOTS` (Standard: `/tmp/wn-shots`).

## 3. Test-Harness (`tests/harness.py`)

### Ablauf

1. `Application()` wird erstellt und über `app.run([])` gestartet.
2. Beim `activate`-Signal wird `start()` aufgerufen, das alle 700 ms `runner()` auslöst.
3. `runner()` poppt die nächste Funktion aus `steps` und führt sie aus.
4. Wenn `steps` leer ist, werden `FAILURES` ausgegeben und die Anwendung beendet.

### Test-Script schreiben

Ein Test-Script definiert globale Schritt-Funktionen und fügt sie zur Liste `steps` hinzu:

```python
def mein_test():
    ed = app.window.editors[0]
    c = ed.canvas
    # ... Aktionen ...
    check(bedingung, "Beschreibung")

steps += [mein_test]
```

### Hilfsfunktionen

| Funktion | Bedeutung |
|----------|-----------|
| `shot(name)` | Speichert einen PNG-Screenshot des Fensters |
| `Gesture(button=1, event=...)` | Stellvertreter für `Gtk.GestureDrag` |
| `drag(canvas, pts, gesture)` | Simuliert eine Zieh-Geste (Begin → Update × n → End) |
| `check(cond, msg)` | Protokolliert ok/FAIL und sammelt Fehler |
| `W` | Platzhalter für einen leeren Schritt (Wartezeit 700 ms) |

### Eingabe simulieren

Die Gesten-Handler von `NotebookCanvas` werden direkt aufgerufen:

```python
# Stift-Stich simulieren
c._on_drag_begin(gesture, x0, y0)
for x, y in punkte:
    c._on_drag_update(gesture, x - x0, y - y0)
c._on_drag_end(gesture, x1 - x0, y1 - y0)

# Stylus (mit Druck)
class PenEvent:
    def get_axis(self, axis):
        return (True, 0.6) if axis == Gdk.AxisUse.PRESSURE else (False, 0.0)
    def get_device_tool(self):
        return Tool()  # get_tool_type() → PEN
    ...
c._on_stylus_down(g, x, y)
```

## 4. Bestehende Tests

### `tests/ui_tools.py`

Prüft (in dieser Reihenfolge):

1. **`s_new`** — Neues Notizbuch erstellen, speichern, öffnen.
2. **`s_tools`** — Alle Werkzeuge:
   - Stift: Strich mit >30 Punkten, Live-Ink-Ebene wird freigegeben.
   - Formen: Kreis, Linie, Rechteck werden erkannt (`style == "ball"`).
   - Textmarker: `tool == "highlighter"`.
   - Text: Textfeld öffnet, Text wird committed.
   - Lasso: 2 Elemente ausgewählt, Auswahl verschoben und skaliert, dupliziert, gelöscht.
   - Radierer: Präzise (teilt Striche) und normal (entfernt Striche).
   - Undo/Redo, Seiten hinzufügen/duplizieren/verschieben/löschen.
3. **`s_hidpi_live`** — Live-Strich sichtbar bei Skalierungsfaktor 1 und 2.
4. **`s_stylus`** — Stift-Eingabe über `GestureStylus`, Strich sichtbar während Spitze unten, committed auf Lift.
5. **`s_perf`** — Performance: 400 Stift-Updates, muss unter 20 ms pro Update bleiben.
6. **`s_close`** — Zur Bibliothek wechseln.
7. **`s_check`** — Datei neu laden: 4 Seiten, GoodNotes-View: 4 Seiten.

### `tests/ui_features.py`

Prüft Touch-Scrollen mit Schwung, Pinch, Gesten, Text auf Linien, Größenregler, Vollbild (siehe `entwicklung.md`).

## 5. Neue Tests schreiben

1. **Neue Datei** unter `tests/` erstellen (z. B. `tests/ui_neu.py`).
2. **Schritt-Funktionen** definieren, die `app.window`, `app.window.editors[0].canvas` etc. verwenden.
3. **`check()`** für Assertions nutzen.
4. **In `steps`** eintragen (am Ende der Datei).
5. **Ausführen:** `python3 tests/harness.py tests/ui_neu.py`.

### Beispiel für einen neuen Werkzeug-Test

```python
def s_neues_werkzeug():
    ed = app.window.editors[0]
    c = ed.canvas
    ed._select_tool("pen")
    # ... etwas zeichnen ...
    els = c.doc.pages[0].elements
    check(len(els) == 1, "neues Werkzeug erzeugt ein Element")

steps += [s_new, W, s_neues_werkzeug]
```

## 6. Performance-Messungen

Umgebungsvariable `WN_PERF_RENDER`:

- `WN_PERF_RENDER=1` (Default in `s_perf`): Jeder Frame wird auch vom Renderer gerendert (teurer).
- `WN_PERF_RENDER=0`: Nur CPU-Anteil gemessen, aussagekräftiger für Vergleiche.

Ziel: Unter 20 ms pro Stift-Update (inkl. Frame).

## 7. Sync ohne GUI testen

```python
from wellnotes import sync
import tempfile, os

lokal = tempfile.mkdtemp()
remote = tempfile.mkdtemp()

# Eine Test-Datei lokal anlegen
with open(os.path.join(lokal, "Test.goodnotes"), "wb") as f:
    f.write(b"dummy")

result = sync.run_sync(lokal, sync.FolderBackend(remote), frozenset(), "test")
print(result.summary())  # z. B. "1 hochgeladen"
```

## 8. Tipps

- Tests ändern nie die echten Benutzer-Einstellungen (`settings.PATH` wird umgeleitet).
- Broadway rendert in Software und spielt keine Animationen ab — für reine Funktionalität ausreichend.
- Bei Problemen mit der Stylus-Eingabe: `GestureStylus` wird nur von GTK mit Tablet-Treibern bereitgestellt; ohne Hardware kann die Test-Klasse `PenEvent` verwendet werden.
