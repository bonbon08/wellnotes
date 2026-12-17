# Datenmodell — WellNotes

## 1. Übersicht

Das Dokument-Modell lebt in `wellnotes/model.py`. Ein Notizbuch (`Document`) besteht aus Seiten (`Page`), die wiederum Elemente (`Stroke`, `Image`, `Text`) und einen Hintergrund (`Background`) enthalten. Anhänge (PDF, Bilder) werden im `Document` als `dict` von ID → Bytes gehalten.

```
Document
├── id (UUID)
├── title
├── pages: [Page, ...]
├── attachments: {id: bytes}
├── cover (Hex-Farbe)
├── created, modified (Unix-Zeit)
├── notes (Markdown-Notizen, „MD“-Ansicht)
├── cards: [{id, front, back, image, box, due}, ...] (Lernkarten)
├── whiteboard (Bool: eine Seite, die am Rand wächst)
├── path (Dateipfad oder None)
├── dirty (Bool)
└── undo_stack / redo_stack (Snapshot-Historie)

Page
├── id (UUID)
├── width, height (GoodNotes-Einheiten)
├── background: Background
├── elements: [Element, ...]
└── version (Render-Cache-Invaliderung)

Background
├── kind: blank | lined | narrow | grid | dotted | pdf
├── color (RGB 0–1)
├── att (Anhang-ID bei "pdf")
└── index (PDF-Seite, 1-basiert)

Element (Stroke | Image | Text)
├── id (UUID)
└── typspezifische Felder
```

## 2. Element-Typen

### Stroke (Tintenstrich)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `id` | `str` | UUID, Großbuchstaben |
| `points` | `list[(x, y, pressure)]` | Punkte mit Druckwert (0.0–1.0) |
| `color` | `tuple(r, g, b, a)` | RGBA, jeweils 0.0–1.0 |
| `width` | `float` | Basis-Stärke in Page Units |
| `tool` | `"pen" \| "highlighter"` | Füller oder Textmarker |
| `style` | `"fountain" \| "ball"` | Druckabhängig oder gleichmäßig |

**Besonderheiten:**
- `bbox()` — Bounding Box inklusive Stärke-Puffer.
- `transformed(fn, scale)` — Gibt einen neuen Strich mit transformierten Punkten zurück.
- `recolored(color)` — Gibt einen neuen Strich mit neuer Farbe (Alpha beibehalten).
- `to_json()` / `from_json(d)` — Serialisation für `wellnotes.json`.
- Bei `tool="highlighter"` wird beim `.goodnotes`-Export die Deckkraft auf 0.4 gesetzt.
- Bei `style="fountain"` wird die Breite beim Export als Durchschnitt über die Druckwerte berechnet (`width * (0.35 + 0.9 * avg_pressure)`).

### Image (Bild)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `id` | `str` | UUID |
| `att` | `str` | Anhangs-ID (verweist auf `Document.attachments`) |
| `x, y` | `float` | Position (obere linke Ecke) |
| `w, h` | `float` | Breite und Höhe |
| `tex` | `str` oder fehlt | LaTeX-Quelle, wenn das Bild eine Formel ist |
| `media` | `str` oder fehlt | Anhangs-ID des Videos bzw. der Sprachnotiz; `att` ist dann das Vorschaubild |
| `media_type` | `"video"` / `"audio"` | Art des Mediums |
| `name` | `str` | Ursprünglicher Dateiname des Mediums |

**Besonderheiten:** `recolored()` gibt sich selbst zurück (Bilder werden nicht umgefärbt). Videos und Sprachnotizen sind Bilder mit `media`: GoodNotes, PDF-Export und Android sehen nur das Vorschaubild; das Medium liegt als zusätzlicher Anhang im ZIP.

### Text (Textfeld)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `id` | `str` | UUID |
| `text` | `str` | Inhalt |
| `x, y` | `float` | Position (obere linke Ecke) |
| `w` | `float` | Breite (Zeilenumbruch erfolgt automatisch) |
| `size` | `float` | Schriftgröße in Page Units |
| `color` | `tuple(r, g, b, a)` | Farbe |
| `font` | `str` | Schriftfamilie (z. B. `"Sans"`) |
| `line_h` | `float` | Zeilenhöhe in Page Units (0 = automatisch aus Layout) |

**Besonderheiten:**
- Mit `line_h > 0` sitzen Textzeilen auf den Papierlinien (liniert, kariert, gepunktet).
- `bbox()` berücksichtigt `h`, das nach dem Rendering aktualisiert wird.
- `with_text(text)` erzeugt ein neues Text-Objekt mit geändertem Inhalt.

## 3. Hintergrund-Typen

| `kind` | Bedeutung |
|--------|-----------|
| `"blank"` | Leeres Papier, nur Farbe |
| `"lined"` | Liniert (Zeilenabstand 29.333 Page Units) |
| `"narrow"` | Eng liniert (0.75 × Linienabstand) |
| `"grid"` | Kariert (0.85 × Linienabstand) |
| `"dotted"` | Gepunktet (0.85 × Linienabstand) |
| `"pdf"` | Importierte PDF-Seite als Hintergrund (`att` = Anhangs-ID, `index` = Seite) |

## 4. Seitengrößen (`PAGE_SIZES`)

Alle Werte in GoodNotes-Einheiten (PDF-Punkt × 11/6):

| Name | Breite × Höhe |
|------|---------------|
| `a4` | 1091,35 × 1543,46 |
| `a4-landscape` | 1543,46 × 1091,35 |
| `letter` | 1122,0 × 1452,0 |
| `a5` | 769,14 × 1091,35 |

## 5. Papierfarben (`PAPER_COLORS`)

| Name | RGB (0–1) |
|------|-----------|
| `white` | (1.0, 1.0, 1.0) |
| `yellow` | (0.996, 0.976, 0.906) |
| `gray` | (0.95, 0.95, 0.95) |
| `dark` | (0.16, 0.16, 0.18) |

## 6. Undo / Redo

Das Undo-System arbeitet mit **Seiten-Snapshots**, nicht mit Kommandos.

### `Document.begin(pages=None, structure=False)`
Erstellt einen Token, der den aktuellen Zustand der übergebenen Seiten (und optional die komplette Seitenliste) einfriert.

### `Document.commit(token)`
Speichert den Token zusammen mit dem *nachherigen* Zustand auf den Undo-Stack. Der Redo-Stack wird geleert. Der Undo-Stack ist auf 200 Einträge begrenzt (älteste fallen raus).

### `Document.undo()` / `Document.redo()`
Wendet den vorherigen/nächsten Zustand an, tauscht Undo/Redo-Stack-Einträge und ruft `_changed()` auf (seitenweise `touch()`, `dirty = True`, `modified = now`).

### Wann wird Undo verwendet?
- `canvas.add_elements()` — Neuer Strich/Bild/Text.
- `canvas._erase_at()` — Radieren (ein Undo-Eintrag pro Radier-Geste).
- `canvas.replace_elements()` — Verschieben, Skalieren, Umfärben, Löschen einer Auswahl.
- `editor._structure_change()` — Seiten hinzufügen/duplizieren/löschen/verschieben.

## 7. Serialisation (`wellnotes.json`)

`Document.to_json()` erzeugt:

```json
{
  "format": "wellnotes",
  "version": 1,
  "id": "<UUID>",
  "title": "Notizbuch",
  "cover": "#3d5a80",
  "created": 1234567890.123,
  "modified": 1234567890.123,
  "pages": [
    {
      "id": "<UUID>",
      "width": 1091.35,
      "height": 1543.46,
      "background": {"kind": "lined", "color": [1,1,1], "att": null, "index": 0},
      "elements": [
        {"kind": "stroke", "id": "...", "color": [...], "width": 2.4, "tool": "pen", "style": "fountain", "points": [[x, y, p], ...]},
        {"kind": "image", "id": "...", "att": "...", "x": ..., "y": ..., "w": ..., "h": ...},
        {"kind": "image", "id": "...", "att": "<Vorschaubild>", "x": ..., "y": ..., "w": ..., "h": ..., "media": "<Audio-Anhang>", "media_type": "audio", "name": "Sprachnotiz.ogg"},
        {"kind": "text", "id": "...", "text": "...", "x": ..., "y": ..., "w": ..., "size": 28.0, "color": [...], "font": "Sans", "line_h": 0.0}
      ]
    }
  ],
  "notes": "# Markdown-Notizen …",
  "cards": [{"id": "...", "front": "Frage", "back": "Antwort", "image": null, "box": 1, "due": 0}],
  "whiteboard": false
}
```

`Document.from_json(d, attachments)` stellt das Dokument wieder her. Elemente werden über `ELEMENT_TYPES` nach `kind` instanziiert.

## 8. Geometrie-Hilfsfunktionen

| Funktion | Zweck |
|----------|-------|
| `point_in_polygon(x, y, poly)` | Raycasting-Test, ob Punkt im Polygon (für Lasso-Auswahl) |
| `dist_point_segment(px, py, ax, ay, bx, by)` | Kürzester Abstand Punkt → Strecke (für Radierer-Hit-Test) |
| `bbox_union(boxes)` | Vereinigung mehrerer Bounding-Boxen |
| `clone_elements(elements)` | Elemente mit neuen IDs klonen (für Einfügen/Duplizieren) |

## 9. Änderungen am Datenmodell

Wenn Sie neue Element-Typen hinzufügen wollen:

1. **Neue Klasse** in `model.py` ableiten (mit `kind`-Attribut, `bbox()`, `transformed()`, `recolored()`, `to_json()`, `from_json()`).
2. **In `ELEMENT_TYPES`** registrieren (`"neuer_typ": NeueKlasse`).
3. **In `canvas.py`** `draw_element()` in `render.py` erweitern (oder direkt in `render.draw_element`).
4. **In `goodnotes.py`** Lesen/Schreiben für den neuen Element-Typ ergänzen (Feldnummer im Element-Record).
5. **In `fileformat.py`** Export-Logik für den neuen Typ ergänzen.
6. **In `model.Page.from_json()`** wird der Typ automatisch über `ELEMENT_TYPES` aufgelöst — nichts weiter nötig.
