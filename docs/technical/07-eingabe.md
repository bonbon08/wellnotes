# Eingabe & Interaktion — WellNotes

## 1. Übersicht

Die Eingabe wird in `wellnotes/canvas.py` (`NotebookCanvas`) behandelt. Alle Geräte (Maus, Touchscreen, Tablet-Stift) laufen über einen `Gtk.GestureDrag`. Die Geräteklasse und der Werkzeugtyp entscheiden, welche Aktion ausgeführt wird.

```
Ereignis (GTK)
    │
    ▼
GestureDrag (down / update / end)
    │
    ▼
_kon_drag_begin → Modus bestimmen (pan, ink, shape, erase, lasso, text)
    │
    ▼
GestureStylus / History-Samples → glatte Striche
    │
    ▼
_kon_drag_end → Änderung committen (Undo), Canvas neu zeichnen
```

## 2. Eingabe-Controller

| Controller | Aufgabe |
|------------|---------|
| `Gtk.GestureDrag` | Haupt-Interaktion: Pan, Zeichnen, Auswahl, Textfelder |
| `Gtk.GestureStylus` | Tablet-Stift: Druck, jede Bewegung während der Spitze unten, Radierer-Spitze |
| `Gtk.EventControllerScroll` | Scrollen, Strg+Rad = Zoom, Shift+Rad = horizontales Scrollen |
| `Gtk.GestureZoom` | Pinch-Zoom (zwei Finger) |
| `Gtk.EventControllerMotion` | Hover (Radierer-Vorschau, Cursor-Wechsel) |

## 3. Geräteklassen

| Quelle / Werkzeugtyp | Aktion |
|----------------------|--------|
| `Gdk.InputSource.TOUCHSCREEN` (ohne Stift, `finger_draw=False`) | Scrollen + Zoomen (Handflächenerkennung) |
| `Gdk.InputSource.TOUCHSCREEN` + `finger_draw=True` | Zeichnen |
| `Gdk.InputSource.PEN` oder `DeviceToolType.PEN` | Zeichnen (Druck steuert Stärke) |
| `DeviceToolType.ERASER` | Radieren |
| Stifttaste gedrückt (BUTTON2/BUTTON3) | Radieren |
| Mittelmaustaste (button == 2) | Pan (Verschieben der Ansicht) |
| Rechte Maustaste (ohne Stift) | Nichts (verweigert) |

**Wichtig:** Sobald ein Stift erkannt wurde (`_stylus_seen = True`), scrollen Finger wieder statt zu zeichnen — das ist die Handflächenerkennung.

## 4. Interaktions-Modi

| Modus | Ausgelöst durch | Wirkung |
|-------|-----------------|---------|
| `pan` | Mittelklick, Touch ohne Stift | Ansicht verschieben (mit kinetischem Auslaufen) |
| `ink` | Stift/Touch, Werkzeug „Stift“ oder „Textmarker“ | Strich wird gezeichnet, live in Ink-Ebene, auf Lift committed |
| `shape` | Werkzeug „Formen“ | Freihand-Form, auf Lift erkannt (Linie, Dreieck, Rechteck, …) |
| `erase` | Werkzeug „Radierer“ oder Radierer-Spitze | Striche entfernen (ganz oder präzise geteilt) |
| `lasso` | Werkzeug „Lasso“ | Polygon zeichnen, Elemente darin auswählen |
| `text` | Werkzeug „Text“ | Klick öffnet Textfeld; Text wird eingetippt und committed |
| `move` / `scale` | Auswahl an Ecke/Rand fassen | Auswahl verschieben oder skalieren |
| `pinch` | Zwei-Finger-Geste | Zoom um Finger-Punkt herum |

## 5. Werkzeuge (`canvas.Tools`)

| Werkzeug | Taste | Standardfarbe | Standardstärke | Besonderheit |
|----------|-------|---------------|----------------|--------------|
| Stift | `P` | Dunkelblau | 2.4 | Druckabhängige Stärke („Füller“) oder gleichmäßig („Kuli“) |
| Textmarker | `H` | Gelb | 22.0 | Liegt unter der Tinte (MULTIPLY-Operator) |
| Radierer | `E` | — | 14.0 | Ganzer Strich oder präzise (Teilstriche) |
| Formen | `S` | Dunkelblau | 2.4 | Erkennung bei Stift-Hochziehen |
| Lasso | `L` | — | — | Auswahl per Kreisbewegung |
| Text | `T` | Dunkelblau | 28.0 | Textfeld, optional auf Papierlinien |

Farben und Größen sind pro Werkzeug speicherbar (drei Presets + beliebiger Slider-Wert). Gespeichert in `settings.get("tools")`.

## 6. Strich-Generierung

### Während des Zeichnens (`_on_drag_update`)

- Bewegungsproben werden aus `GestureStylus.get_backlog()` oder `Event.get_history()` geholt.
- Proben werden nur verwendet, wenn sie plausibel zwischen letztem und aktuellem Punkt liegen (manche Tablets liefern dort falsche Koordinaten).
- Punkte werden in Page Units umgerechnet (`to_page`).
- Mindestabstand zwischen Punkten: `0.8 * zoom` (vermeidet zu viele Punkte bei geringen Bewegungen).
- Druckwert: `0.5` falls nicht verfügbar, sonst vom Stylus-Achse `PRESSURE`.

### Beim Loslassen (`_finish_ink`)

- Bei Werkzeug „Formen“: `shapes.recognize(pts)` versucht, eine geometrische Form zu erkennen. Bei Erfolg werden die Punkte ersetzt.
- Bei Werkzeug „Stift“: Ein einzelner Punkt wird zu einem winzigen Strich ergänzt (damit er sichtbar ist).
- Ein `Stroke`-Objekt wird erstellt und via `canvas.add_elements()` ins Dokument committed (mit Undo).

## 7. Radierer

### Hit-Test (`_stroke_hit`)
Prüft, ob ein Strich innerhalb des Radierer-Radius `r` liegt. Dabei werden Stichproben entlang der Radierer-Bewegung verwendet.

### Präzises Radieren (`_split_stroke`)
Für jeden Punkt des Strichs wird geprüft, ob er im Radius liegt. Nicht-getroffene Punkte werden zu neuen, kürzeren Strichen zusammengefasst. So bleibt der nicht berührte Teil eines Strichs erhalten.

## 8. Lasso-Auswahl

1. Nutzer zeichnet ein geschlossenes Polygon (`_lasso`).
2. Bei Stift-Hochziehen (`_finish_lasso`) wird geprüft, welche Elemente im Polygon liegen:
   - **Striche:** Stichproben der Punkte (max. 24), mindestens 50 % müssen innerhalb sein.
   - **Bilder/Text:** Mitte der Bounding Box muss innerhalb sein.
3. Gewählte Elemente werden in `canvas.selection` gespeichert (`{page, ids, bbox}`).

## 9. Auswahl-Operationen

| Aktion | Methode | Wirkung |
|--------|---------|---------|
| Verschiehen | `replace_elements` + `_transform_fn()` | Elemente um Offset verschoben |
| Skalieren | `replace_elements` + `_transform_fn()` | Um Anker-Punkt skaliert |
| Umfärben | `recolor_selection(color)` | Elemente mit neuer Farbe (Alpha beibehalten) |
| Duplizieren | `duplicate_selection()` | Kopien +30, +30 versetzt |
| Löschen | `delete_selection()` | Elemente entfernt |
| Einfügen | `paste_elements()` | Klone mittig auf sichtbarer Seite |

Während einer Bewegung/Skalierung wird eine Auswahl-Textur erstellt und nur diese bewegt (performant).

## 10. Textfelder

1. Klick mit Text-Werkzeug → `_start_text()` sucht bestehendes Textfeld unter dem Cursor oder erstellt ein neues.
2. Ein `Gtk.TextView` wird als Overlay auf der Canvas platziert (`_place_text_editor`).
3. Bei `line_h > 0` (Text auf Linien): Zeilenhöhe fest, Basislinie knapp über der Papierlinie, Pixel-Abstand angepasst.
4. `commit_text()`: Text aus dem Buffer lesen, als `Text`-Element ins Dokument committen oder bestehendes ersetzen. Leerer Text löscht das Feld.
5. Esc oder Fokus-Verlust committet automatisch.

## 11. Zoom & Scrollen

- **Strg + Mausrad:** Zoom um Cursor-Punkt herum.
- **Pinch (zwei Finger):** Zoom um Finger-Zentrum, Inhalt bleibt unter den Fingern.
- **Strg + 0 / Knopf „An Breite anpassen“:** `zoom_fit()`.
- **Kinetic Scrolling:** Nach schnellem Wisch gleitet die Ansicht noch kurz (`_kinetic_tick` mit exponentiellem Verfall).
- **Seiten-Cache:** Wird bei Zoom-Änderung neu angefordert (`_schedule_rerender` nach 180 ms).

## 12. Cursor & Visuelles Feedback

| Situation | Cursor |
|-----------|--------|
| Stift | `crosshair` |
| Radierer (Hover) | `none` (Radierer-Kreis wird gezeichnet) |
| Auswahl + Move | `move` |
| Auswahl + Scale (Ecke) | `nwse-resize` |
| Text | `text` |

Die Radierer-Größe wird als halbtransparenter Kreis am Cursor angezeigt (`_snapshot_overlays`).

## 13. Änderungen an der Eingabe

Wenn Sie neue Interaktionen hinzufügen:

1. **Neuen Werkzeug-Typ:** `Tools`-Attribut hinzufügen, in `editor._build_toolbar` eine Option hinzufügen, in `canvas._on_drag_begin` einen neuen Modus behandeln.
2. **Neue Geste:** Einen neuen `Gtk.EventController` in `NotebookCanvas.__init__` hinzufügen und die Signale verbinden.
3. **Neuen Modus:** In `_on_drag_begin`, `_on_drag_update`, `_on_drag_end` verzweigen. Den Modus in `self._mode` speichern.
4. **Druck-Unterstützung:** Über `ev.get_axis(Gdk.AxisUse.PRESSURE)` und `ev.get_device_tool().get_tool_type()` auslesen.
