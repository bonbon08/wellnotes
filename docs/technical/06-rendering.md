# Rendering-Pipeline — WellNotes

## 1. Übersicht

Das Rendering lebt in `wellnotes/render.py` und `wellnotes/canvas.py`. Ziel ist flüssiges Scrollen und Schreiben auch auf älteren Tablets. Dazu werden Seiten im Hintergrund als Bitmaps gerendert, als GPU-Texturen hochgeladen und nur geänderte Bereiche neu übertragen.

```
Document + ResourceCache
    │
    ▼
canvas._Renderer (Hintergrund-Thread)
    │  render.page_surface() → Cairo ImageSurface
    │
    ▼
canvas._Cache (pro Seite)
    │  Cairo-Surface + GPU-Texturen (Streifen à 256 Zeilen)
    │
    ▼
NotebookCanvas.do_snapshot() (Haupt-Thread, jeder Frame)
    │  Gdk.Texture-Streifen werden von der GPU skaliert gezeichnet
    │  + Live-Ink-Ebene + Auswahl-Textur + Radierer-Vorschau
    │
    ▼
Bildschirm (GTK 4 Renderer)
```

## 2. ResourceCache (`render.py`)

`ResourceCache(doc)` hält dekodierte Anhänge pro Dokument im Cache:

- **PDFs:** Poppler-Dokumente aus `attachments/` (Seitenvorlagen, importierte PDFs). Nicht thread-sicher — jeder Render-Thread hat eigene Instanz.
- **Bilder:** Cairo-Oberflächen aus PNG/JPEG/etc. (über GdkPixbuf).

## 3. Seiten-Cache (`canvas._Cache`)

Eine gerenderte Seite besteht aus:

| Bestandteil | Bedeutung |
|-------------|-----------|
| `cairo.ImageSurface` | Vollständige Seiten-Bitmap in Zoom-Auflösung |
| `strips[]` | GPU-Texturen, eine pro 256 Zeilen (plus eine Überlapp-Zeile pro Seite für saubere Kanten) |
| `version` | Seiten-Version; bei `!= page.version` ist der Cache veraltet |
| `scale` | Render-Skalierung (Geräte-PX pro Page Unit) |

**Streifen-Logik:** Jeder Streifen umfasst eine Zeile mehr oben und unten als die eigentlichen 256 Zeilen. Beim Filtern an den Streifen-Kanten mischen sich echte Seiten-Pixel statt Transparenz — so vermeidet man dünne graue Linien über der Seite.

## 4. Render-Thread (`canvas._Renderer`)

- Läuft dauerhaft im Hintergrund (`threading.Thread`, daemon).
- Nimmt Render-Jobs aus einer Queue entgegen.
- Rendert eine Seite via `render.page_surface()` (Cairo) und schickt das Ergebnis über `GLib.idle_add()` zurück in den Haupt-Thread.
- Fehler werden abgefangen (`print`), die Seite bleibt leer — der Thread stirbt nicht.

**Job-Key:** `(page.id, page.version, round(scale, 4), skip)`. Doppelte Anfragen für denselben Key werden ignoriert.

## 5. Inkrementelles Zeichnen (Live Ink)

Während der Nutzer zeichnet:

1. `_ink_begin()` erstellt eine screen-große Cairo-Oberfläche (`_ink_layer`).
2. Jeder neue Strich-Segment wird direkt in diese Ebene gemalt (`_ink_extend()`).
3. Nur die berührten GPU-Tiles (`_ink_tiles`, à 128 PX) werden als `Gdk.MemoryTexture` neu hochgeladen.
4. Beim Stift-Hochziehen (`_finish_ink`) wird der Strich als `Stroke`-Element ins Dokument committed, die Seite wird im Seiten-Cache neu gemalt (`_paint_onto_cache`), die Ink-Ebene wird aufgelöst (`_ink_end`).

Vorteil: Ein langer Strich kostet nur wenige hundert Kilobyte pro Neuzeichnung statt der kompletten Seite.

## 6. Auswahl-Textur

Wenn Elemente ausgewählt und verschoben/skaliert werden:

1. `_make_selection_texture()` rendert die ausgewählten Elemente einmal in eine Cairo-Oberfläche.
2. Während der Bewegung wird nur diese Textur verschoben (`_sel_tex`), nicht die komplette Seite neu gerendert.
3. Nach Abschluss (`_finish_transform`) wird die Textur verworfen und die Seite invalidiert.

## 7. Radierer

- **Normaler Radierer:** Berührte Striche werden aus `page.elements` entfernt, die betroffene Region wird im Cache neu gezeichnet (`_repaint_region`).
- **Präziser Radierer** (`eraser_precise = True`): Striche werden an den Berührungspunkten gesplittet (`_split_stroke`), nur die berührten Stücke verschwinden. Der Rest bleibt als neue, kürzere Striche erhalten.

## 8. Thumbnails

In `editor._render_thumbs()` werden Seiten-Vorschaubilder für die Seitenleiste erzeugt:

- Rendered mit `render.page_surface(page, res, 240 / page.width)` (etwa 240 PX breit).
- Als `Gdk.Texture` im `_thumbs`-Dict gecachet (Key: `page.id`, geprüft auf `page.version`).
- Wird nur gerendert, wenn gerade kein Zeichen-Modus aktiv ist (`self.canvas._mode is None`).

## 9. PDF-Export (`render.export_pdf`)

Verwendet `cairo.PDFSurface`. Jede Seite erhält die richtige Größe (`width / GN_SCALE`, `height / GN_SCALE`). Es wird vektorgrafisch gerendert (`vector=True`), d. h. Handschrift und Text bleiben beim Zoomen scharf.

## 10. Seitenvorlagen für GoodNotes (`render.page_template_pdf`)

Erzeugt ein einseitiges PDF aus Hintergrund (+ Textfelder) für den GoodNotes-Export. Das PDF wird als Anhang in den `.goodnotes`-Container eingebettet.

## 11. Speicher-Verwaltung

### Cache-Eviction (`canvas._evict`)

Bei jedem Frame werden Seiten-Caches entfernt, die nicht im sichtbaren Bereich (plus/minus 2 Seiten) liegen. So bleibt der Speicherverbrauch auch bei langen Notizbüchern gering.

### Max. Cache-Größe

`MAX_CACHE_PIXELS = 10_000_000`. Die Render-Skalierung wird so gedrosselt, dass eine Seite maximal ca. 10 Megapixel belegt (`_desired_scale`).

## 12. Render-Funktionen im Detail (`render.py`)

| Funktion | Aufgabe |
|----------|---------|
| `draw_background(cr, page, res, vector)` | Papierfarbe, Linien/Raster/Punkte, PDF-Hintergrund |
| `draw_stroke(cr, s)` | Strich (druckabhängige Kontur, Hervorheber-Modus) |
| `draw_text(cr, t)` | Text via Pango, optional zeilenweise auf Linien |
| `draw_image(cr, im, res)` | Bild aus ResourceCache |
| `draw_elements(cr, page, res, clip, skip)` | Alle Elemente (Bilder zuerst, dann Tinte) |
| `page_surface(page, res, scale, skip)` | Komplette Seite als Cairo-Surface |
| `surface_to_texture(surf)` | Cairo-Surface → Gdk.MemoryTexture |
| `thumbnail_jpeg(page, res, width)` | JPEG-Vorschaubild |
| `export_pdf(doc, res, path, pages)` | Vektor-PDF-Export |
| `page_template_pdf(page, res, include_text)` | Einseitiges PDF für GoodNotes-Container |
| `paper_lines(page)` | Linienabstand, erste Linie, linker Rand (für Text auf Linien) |
| `text_layout(cr, t)` | Pango-Layout für ein Text-Element |

## 13. Änderungen am Rendering

Wenn Sie neue visuelle Elemente oder Rendering-Verhalten hinzufügen:

1. **Neuen Element-Typ rendern:** `render.draw_element(cr, el, res)` erweitern (Switch auf `el.kind`).
2. **Neuen Hintergrund-Typ:** `render.draw_background()` erweitern (neuer `bg.kind`-Zweig).
3. **Neuen Overlay im Canvas:** `canvas._snapshot_overlays()` erweitern (z. B. für ein Lineal oder Lineal-Hilfslinien).
4. **Cairo vs. GPU:** Statische Seiteninhalte → Cairo-Surface + GPU-Textur. Dynamisch ändernde Inhalte während der Interaktion → direkte Cairo-Zeichnung im `do_snapshot`-Frame (z. B. Live-Ink, Auswahl-Rahmen, Radierer-Vorschau).
