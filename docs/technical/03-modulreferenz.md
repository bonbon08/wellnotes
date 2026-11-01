# Modulreferenz — WellNotes

Jede Datei unter `wellnotes/` wird hier dokumentiert. Klassen, Methoden, Attribute und wichtige Konstanten sind aufgelistet. Signaturen sind vereinfacht dargestellt.

---

## app.py — Anwendung und Hauptfenster

### `APP_ID = "io.github.wellnotes.WellNotes"`
Anwendungs-ID für Desktop-Eintrag, Icon und Dateizuordnung.

### `class Window(Adw.ApplicationWindow)`
Hauptfenster mit `Adw.NavigationView` (Bibliothek ↔ Arbeitsbereich).

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `tools` | `Tools` | Gemeinsame Werkzeug-Einstellungen |
| `editors` | `list[Editor]` | Geöffnete Notizbuch-Tabs |
| `library` | `Library` | Bibliotheks-Seite |
| `workspace` | `Workspace` | Arbeitsbereich mit Tabs und Split-View |
| `sync` | `SyncManager` | Synchronisations-Manager |

**Wichtige Methoden:**
- `open_document(path, doc=None)` — Öffnet ein Notizbuch (oder lädt es via `fileformat.load`). Verhindert doppelte Öffnung desselben Pfads.
- `close_documents(path)` — Schließt Tabs eines Pfads oder Ordners (vor Verschieben/Löschen).
- `show_workspace()` / `show_library(pane)` — Navigiert zwischen Bibliothek und Arbeitsbereich.
- `show_preferences()` — Öffnet den Einstellungsdialog.

### `class Application(Adw.Application)`
- `do_startup()` — CSS, Icons, Aktionen (about, preferences, quit), Tastenkürzel (`<Control>comma`, `<Control>q`).
- `do_activate()` — Erzeugt und zeigt das Hauptfenster.
- `do_open(files, n, hint)` — Datei-Öffnen vom Dateimanager aus (`.goodnotes` öffnen, andere importieren).
- `main()` — Einstiegspunkt: `Application().run(sys.argv)`.

---

## library.py — Bibliotheks-Seite

### `library_root()`
Gibt den Bibliotheksordner zurück: `WELLNOTES_LIBRARY` oder `settings.get("library")`, sonst `~/Dokumente/WellNotes`. Wird bei Bedarf erstellt.

### `unique_path(folder, name, ext="")`
Gibt einen nicht existierenden Pfad zurück (fügt „ 2“, „ 3“ … an, falls nötig). Entfernt Slashes aus dem Namen.

### `class CoverPicture(Gtk.Picture)`
Bild mit fester Größe unabhängig vom Intrinsischen der Paintable.

### `class Library(Adw.NavigationPage)`
Die Bibliotheks-Ansicht mit FlowBox (Raster), Suche, Sortieren, Drag & Drop, Datei-Monitor.

**Öffentliche Methoden:**
- `refresh()` — Liest den Ordner neu ein, baut Karten, aktualisiert Titel/Untertitel.
- `items()` — Gibt `(kind, path)`-Tupel zurück (Ordner oder `.goodnotes`-Dateien), gefiltert nach Suche und sortiert.
- `new_notebook()` — Dialog für neues Notizbuch (Titel, Format, Papier, Umschlag).
- `new_folder()` — Erstellt einen Unterordner.
- `import_dialog()` / `import_folder_dialog()` — Datei- bzw. Ordner-Import.
- `import_bulk(path)` — Hintergrund-Import eines Ordnerbaums oder ZIP (Notion). Zeigt Fortschrittsbanner.
- `import_paths(paths, open_single=False)` — Importiert eine Liste von Pfaden.
- `import_path(path)` — Importiert eine einzelne Datei (kopiert `.goodnotes`, konvertiert PDF/MD/Bild).
- `rename_path(path, name)` / `rename_dialog(path)` — Umbenennen (schließt offene Tabs vorher).
- `duplicate(path)` — Kopiert eine Datei.
- `delete(path)` — Löscht (Papierkorb, falls möglich).
- `move_dialog(path)` — Verschiebt in einen anderen Bibliotheksordner.
- `export_pdf(path)` — Exportiert als PDF via `render.export_pdf`.
- `on_sync_state(running, message, error)` — Aktualisiert Sync-Button und Spinner.
- `update_sync_visibility()` — Zeigt/blendet Sync-Button je nach Konfiguration.

**Konstanten:**
- `IMPORT_EXTS` — Unterstützte Import-Endungen (`.pdf`, `.md`, `.markdown`, Bilder).

---

## editor.py — Notizbuch-Editor

### Konstanten

| Name | Typ | Bedeutung |
|------|-----|-----------|
| `PEN_COLORS` | `list[tuple]` | 5 Stiftfarben (dunkelblau, blau, rot, grün, lila) |
| `HL_COLORS` | `list[tuple]` | 5 Textmarker-Farben |
| `SIZES` | `dict` | Presets und Slider-Bereiche pro Werkzeug (`pen`, `shape`, `highlighter`, `text`, `eraser`) |
| `SIZE_ATTR` | `dict` | Mapping Werkzeug → `Tools`-Attribut |

### `class Swatch(Gtk.ToggleButton)`
Farbkasten mit Kreiszeichnung und schwarzem Rand.

### `class Dot(Gtk.ToggleButton)`
Größen-Vorgabe als gefüllter Kreis (Skaliert logarithmisch).

### `class SizeControl(Gtk.Box)`
Drei Größen-Vorgaben plus Popover mit Slider (logarithmisch) und SpinButton für beliebige Werte. Speichert Presets in `settings.get("tools")`.

### `class Editor(Adw.Bin)`
Ein geöffnetes Notizbuch in einem Tab.

**Attribute:**
- `doc` — Das `Document`-Modell.
- `canvas` — Das `NotebookCanvas`.
- `header` — Die `Adw.HeaderBar` (Titelleiste).
- `split` — `Adw.OverlaySplitView` für die Seitenleiste.
- `_save_id`, `_saving` — Autosave-Steuerung.

**Wichtige Methoden:**
- `save(sync=False)` — Speichert das Dokument (asynchron im Thread oder synchron). Automatisch nach 1,5 s Inaktivität.
- `close()` — Speichert, commitet Text, entfernt Editor aus der Liste.
- `undo()` / `redo()` — Undo/Redo über das Dokument.
- `copy()` / `cut()` / `paste()` — Zwischenablage (interne Element-Liste + Textur).
- `add_page(after=True)` / `duplicate_page()` / `delete_page()` / `move_page()` — Seitenoperationen.
- `change_template()` — Papiervorlage ändern (eine Seite oder alle).
- `export_pdf()` / `export_goodnotes()` — Export-Dialoge.
- `rename()` — Notizbuch umbenennen.

**Tastenkürzel (in `_install_actions`):**
`Strg+Z/Y`, `Strg+X/C/V/D`, `Entf`, `Strg+Umschalt+N`, `Strg+0/+/-`, `BildAuf/BildAb`, `Strg+S`, `Strg+E`, `F11`, `Alt+←`, `Strg+T`, `Strg+W`, `Strg+Tab`, `Strg+\\`, `P/H/E/S/L/T`.

---

## canvas.py — Zeichenfläche

### Konstanten

| Name | Wert | Bedeutung |
|------|------|-----------|
| `PAD` | 40.0 | Seitenabstand in Page Units |
| `MAX_CACHE_PIXELS` | 10.000.000 | Max. Pixel pro Seiten-Cache |
| `STRIP` | 256 | Zeilen pro GPU-Textur-Streifen |
| `HANDLE` | 9 | Auswahl-Handle in Screen-PX |
| `INK_TILE` | 128 | Geräte-PX pro GPU-Textur-Tile der Live-Ink-Ebene |

### `class Tools`
Gemeinsame Werkzeug-Einstellungen, geteilt zwischen allen Editoren.

| Attribut | Standard | Bedeutung |
|----------|----------|-----------|
| `tool` | `"pen"` | Aktives Werkzeug |
| `pen_color` | `(0.08, 0.08, 0.1, 1)` | Stiftfarbe |
| `pen_width` | `2.4` | Stiftstärke |
| `pen_style` | `"fountain"` | `"fountain"` oder `"ball"` |
| `hl_color` / `hl_width` | Gelb / 22.0 | Textmarker |
| `shape_color` / `shape_width` | Dunkelblau / 2.4 | Formwerkzeug |
| `eraser_size` | `14.0` | Radierer-Größe |
| `eraser_precise` | `False` | Präzises Radieren (Teilstriche) |
| `text_size` | `28.0` | Textgröße |
| `text_color` | Dunkelblau | Textfarbe |
| `text_on_lines` | `True` | Text auf Papierlinien |
| `finger_draw` | `False` | Mit dem Finger zeichnen |

### `class _Cache`
Gerenderte Seite: Cairo-Oberfläche plus lazy hochgeladene GPU-Texturen in Streifen.

### `class _Renderer`
Render-Thread für Seiten-Caches (nicht blockierend beim Scrollen).

### `class NotebookCanvas(Gtk.Widget)`
Die Zeichenfläche mit eigenem Scrollen, Zoomen und Eingabe.

**Signale:**
- `changed` — Inhalt hat sich geändert.
- `page-changed(int)` — Aktuelle Seite geändert.
- `selection-changed(bool)` — Auswahl erscheint/verschwindet.
- `zoom-changed(float)` — Zoom geändert.

**Wichtige Methoden:**
- `relayout()` — Berechnet Seitenpositionen (zentriert, vertikal gestapelt).
- `set_zoom(zoom, sx, sy)` — Zoom um einen Bildschirm-Punkt herum.
- `zoom_fit()` — An Breite anpassen.
- `scroll_to_page(i)` — Zu Seite i scrollen.
- `invalidate(page=None)` — Seite(n) neu rendern.
- `add_elements(page, elements)` — Elemente hinzufügen (mit Undo).
- `replace_elements(page, mapping)` — Elemente ersetzen/löschen (Verschieben, Skalieren, Umfärben).
- `delete_selection()` — Ausgewählte Elemente löschen.
- `recolor_selection(color)` — Auswahl umfärben.
- `duplicate_selection()` — Auswahl duplizieren (+30, +30 versetzt).
- `paste_elements(elements, page)` — Elemente einfügen (mittig auf sichtbarer Seite).
- `insert_image(att, page)` — Bild als Anhang einfügen.
- `start_text(sx, sy)` / `commit_text()` — Textfeld erstellen/bearbeiten.

**Werkzeuge:** `pen`, `highlighter`, `eraser`, `shape`, `lasso`, `text`.

**Interaktions-Modi (intern):** `None`, `pan`, `ink`, `shape`, `erase`, `lasso`, `move`, `scale`, `text`, `pinch`.

**Eingabe-Controller:**
- `Gtk.GestureDrag` — Ziehen (Pan, Zeichnen, Auswahl, Text).
- `Gtk.GestureStylus` — Tablet-Stift (Druck, Radierer-Spitze).
- `Gtk.EventControllerScroll` — Scrollen/Zoomen (Strg+Rad = Zoom).
- `Gtk.GestureZoom` — Pinch-Zoom.
- `Gtk.EventControllerMotion` — Hover (Radierer-Vorschau, Cursor).

---

## model.py — Datenmodell

### Konstanten

| Name | Typ | Bedeutung |
|------|-----|-----------|
| `PAGE_SIZES` | `dict` | a4, a4-landscape, letter, a5 in GoodNotes-Einheiten |
| `PAPER_COLORS` | `dict` | white, yellow, gray, dark (RGB 0–1) |
| `COVER_COLORS` | `list[str]` | 10 Umschlagfarben (Hex) |
| `ELEMENT_TYPES` | `dict` | `{"stroke": Stroke, "image": Image, "text": Text}` |

### `new_id()`
Gibt eine UUID (Großbuchstaben) zurück.

### `class Stroke`
Ein Tintenstrich.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `id` | `str` | UUID |
| `points` | `list[(x, y, pressure)]` | Punkte mit Druck |
| `color` | `tuple(r, g, b, a)` | Farbe |
| `width` | `float` | Stärke |
| `tool` | `"pen" \| "highlighter"` | Werkzeug |
| `style` | `"fountain" \| "ball"` | Füller oder Kuli |

**Methoden:** `bbox()`, `transformed(fn, scale)`, `recolored(color)`, `to_json()`, `from_json(d)`.

### `class Image`
Ein eingebettetes Bild.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `id` | `str` | UUID |
| `att` | `str` | Anhangs-ID |
| `x, y, w, h` | `float` | Position und Größe |

### `class Text`
Ein Textfeld.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `id` | `str` | UUID |
| `text` | `str` | Inhalt |
| `x, y, w` | `float` | Position, Breite |
| `size` | `float` | Schriftgröße |
| `color` | `tuple` | Farbe |
| `font` | `str` | Schriftfamilie |
| `line_h` | `float` | Zeilenhöhe (0 = automatisch) |

### `class Background`
Seitenhintergrund.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `kind` | `"blank" \| "lined" \| "narrow" \| "grid" \| "dotted" \| "pdf"` | Papierart |
| `color` | `tuple` | Papierfarbe |
| `att` | `str\|None` | PDF-Anhang (bei `"pdf"`) |
| `index` | `int` | PDF-Seite (1-basiert) |

### `class Page`
Eine Notizbuch-Seite.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `id` | `str` | UUID |
| `width, height` | `float` | Seitengröße |
| `background` | `Background` | Hintergrund |
| `elements` | `list` | Elemente (Stroke/Image/Text) |
| `version` | `int` | Wird bei jeder Änderung hochgezählt (für Render-Caches) |

**Methoden:** `touch()`, `blank_copy()`, `duplicate()`, `to_json()`, `from_json(d)`.

### `class Document`
Das vollständige Notizbuch.

| Attribut | Typ | Bedeutung |
|----------|-----|-----------|
| `id` | `str` | UUID |
| `title` | `str` | Titel |
| `pages` | `list[Page]` | Seiten |
| `attachments` | `dict[str, bytes]` | Anhänge (PDF, Bilder) |
| `cover` | `str` | Umschlagfarbe (Hex) |
| `created, modified` | `float` | Zeitstempel |
| `path` | `str\|None` | Dateipfad |
| `dirty` | `bool` | Unbeendete Änderungen |
| `undo_stack, redo_stack` | `list` | Undo/Redo (max. 200) |

**Methoden:**
- `add_attachment(data)` — Fügt Anhang hinzu, gibt ID zurück (Deduplizierung).
- `begin(pages, structure)` / `commit(token)` — Undo-fähige Änderung starten/committen.
- `undo()` / `redo()` — Zurück/Vor.
- `to_json()` / `from_json(d, attachments)` — Serialisation.

### Hilfsfunktionen
- `point_in_polygon(x, y, poly)` — Punkt-in-Polygon-Test (für Lasso).
- `dist_point_segment(px, py, ax, ay, bx, by)` — Punkt-Strecke-Abstand (für Radierer).
- `bbox_union(boxes)` — Vereinigung von Bounding-Boxen.
- `clone_elements(elements)` — Elemente klonen mit neuen IDs.

---

## render.py — Cairo-Rendering

### `class ResourceCache`
Dekodierte Anhänge (PDF-Dokumente und Bild-Oberflächen) pro Dokument.

**Methoden:** `pdf(att)` → Poppler-Dokument, `image(att)` → Cairo-Surface.

### `draw_background(cr, page, res, vector=True)`
Zeichnet Papierfarbe, Linien/Raster/Punkte oder PDF-Hintergrund.

### `draw_stroke(cr, s)`
Zeichnet einen Strich (Hervorheber mit MULTIPLY-Operator, druckabhängige Kontur für Füller).

### `draw_text(cr, t)`
Zeichnet Text via Pango, optional zeilenweise auf Papierlinien (`line_h`).

### `draw_image(cr, im, res)`
Zeichnet ein Bild aus dem ResourceCache.

### `draw_elements(cr, page, res, clip, skip)`
Zeichnet alle Elemente (Bilder zuerst, damit Tinte oben liegt).

### `page_surface(page, res, scale, skip)`
Rendert eine Seite als Cairo-Oberfläche in gegebener Skalierung.

### `surface_to_texture(surf)`
Wandelt Cairo-Oberfläche in `Gdk.MemoryTexture` um.

### `thumbnail_jpeg(page, res, width=480)`
Erzeugt JPEG-Vorschaubild einer Seite.

### `export_pdf(doc, res, path, pages=None)`
Exportiert Vektor-PDF (Originalgröße, Handschrift bleibt scharf).

### `page_template_pdf(page, res, include_text=True)`
Einseitiges PDF von Hintergrund + Textfelder für GoodNotes-Export.

---

## fileformat.py — Dateiformat und Import

### `EXT = ".goodnotes"`

### `load(path)`
Lädt ein Notizbuch. Bevorzugt `wellnotes.json` (verlustfrei), falls Signatur passt. Sonst GoodNotes-Import.

### `save(doc, path, res=None)`
Schreibt ein Notizbuch als `.goodnotes`-ZIP + `wellnotes.json`. Atomar (Temp-Datei + `os.replace`).

### `new_notebook(title, size, paper, color, cover)`
Erstellt ein neues leeres Dokument.

### `pdf_pages(doc, data)`
Importiert PDF als Seitenhintergründe (Poppler).

### `markdown_pages(doc, text, base_dir, size, resolver)`
Setzt Markdown als PDF-Seiten (Obsidian-kompatibel).

### `import_file(path)`
Erstellt ein Dokument aus PDF/Markdown/Bild.

### `read_thumbnail(path)` / `read_cover_color(path)`
Liest Vorschaubild bzw. Umschlagfarbe aus einer `.goodnotes`-Datei.

### `fit_image(att, iw, ih, page, cx, cy, max_frac)`
Passt ein Bild in eine Seite ein (zentriert, max. 80% der Seite).

---

## goodnotes.py — GoodNotes-Container-Codec

### `GN_SCALE = 11 / 6`
Umrechnungsfaktor PDF-Punkt → GoodNotes-Einheit.

### `SCHEMA_VERSION = 24`

### Protobuf-Wire-Format
- `_varint(b, i)` — Varint dekodieren.
- `pb_parse(b)` — Nachricht in `{field: [values]}` parsen.
- `pb_records(b)` — Längen-präfixierte Nachrichtenfolge iterieren.
- `class Msg` — Protobuf-Nachrichten bauen (Feld-Reihenfolge erhalten).

### Apple LZ4
- `apple_lz4_decode(b)` — Apple-LZ4-Frame dekodieren (`bv41`, `bv4-`, `bv4$`).
- `apple_lz4_encode(data)` — Literal-only LZ4-Block kodieren.

### tpl (troydhanson)
- `tpl_load(b)` — tpl-Bild laden.
- `tpl_dump_stroke(width, types, moves, quads)` — tpl für Strich bauen.
- `decode_stroke_path(blob, samples=6)` — Strichgeometrie dekodieren (Quadratische Bézier → abgeflacht).
- `encode_stroke_path(width, points)` — Polyline in Quadrate-Bézier umwandeln (Midpoint-Schema).

### `read_goodnotes(path_or_file)`
Liest eine `.goodnotes`-Datei vollständig (Titel, Seiten, Elemente, Anhänge, Thumbnail).

### `write_goodnotes(zf, title, pages, attachments, thumbnail)`
Schreibt GoodNotes-Container in eine offene ZipDatei (Index, Notizen, Anhänge).

### `is_goodnotes_native(path_or_file)`
Prüft, ob eine Datei ein echtes GoodNotes-Format ist (`index.events.pb` vorhanden).

---

## markdown.py — Markdown-Parser und Typesetter

### `class Resolver`
Löst Bild-/Embed-Ziele auf (relativ zur Notiz, im Obsidian-Vault).

### `parse_blocks(lines)`
Parst Markdown-Zeilen in Block-Typen: `para`, `heading`, `hr`, `quote`, `callout`, `list`, `table`, `code`, `math`, `image`, `embed`, `hr`.

### `inline_markup(text, mono, math_pool)`
Wandelt Markdown-Inline-Syntax in Pango-Markup um (Fett, Kursiv, Code, Links, Wikilinks, Callouts, Highlights, Tags, Fußnoten, LaTeX `$…$`).

### `typeset_pdf(text, width, height, base_dir, resolver, pdf_embeds)`
Setzt Markdown als PDF (Cairo PDFSurface). Embedded PDFs werden in `pdf_embeds` gesammelt.

### Unterstützte Obsidian-Syntax
`[[Wikilink|Alias]]`, `![[bild.png|300]]`, `![[Notiz#Überschrift]]`, `> [!note] Titel`, `==Markierung==`, `#tags`, `[^1]`, `%%Kommentare%%`, YAML-Frontmatter, LaTeX `$$…$$`.

---

## mathrender.py — LaTeX-Formeln

### `available()`
`True` wenn Matplotlib und librsvg verfügbar.

### `class Box`
Abgeleitete Formel: `w`, `h`, `d` (Breite, Höhe, Tiefe).

### `class SvgBox(Box)`
Formel als SVG (via Matplotlib mathtext + librsvg).

### `class TextBox(Box)`
Fallback: TeX-Quelle kursiv.

### `class HBox(Box)`
Horizontaler Box (mehrere Formeln nebeneinander).

### `class GridBox(Box)`
Raster für Matrizen (`pmatrix`, `bmatrix`, …), `cases`, `aligned`.

### `layout(tex, size)`
Layt eine Inline-Formel (ohne `$`-Delimiter).

### `display(tex, size)`
Layt eine abgesetzte Formel (`$$…$$`), Zeilen via `\\` gestapelt.

### Unterstützte Umgebungen
`matrix`, `pmatrix`, `bmatrix`, `vmatrix`, `Vmatrix`, `Bmatrix`, `smallmatrix`, `cases`, `rcases`, `aligned`, `align`, `align*`, `split`, `gather`, `gathered`, `equation`, `equation*`.

---

## importers.py — Bulk-Import

### `collect(src_dir, include_pdfs=True)`
Listet importierbare Dateien in einem Ordnerbaum (ignoriert versteckte Ordner, `.obsidian`, `.git`, `node_modules`, `logseq`, `_resources`).

### `import_folder(src_dir, dest_parent, name, progress, cancelled)`
Importiert einen Markdown-Ordner/Obsidian-Vault. Jede Notiz wird ein Notizbuch. PDFs, die eingebettet sind, werden als zusätzliche Seiten angehängt.

### `import_zip(path, dest_parent, name, progress, cancelled)`
Importiert ein ZIP (z. B. Notion "Markdown & CSV"). Schachtelteile (Part-N.zip) werden rekursiv entpackt.

---

## shapes.py — Formerkennung

### `recognize(points)`
Erkennt Linie, Dreieck, Rechteck, Polygon, Ellipse aus einer handgezeichneten Polylinie. Verwendet Douglas-Peucker-Vereinfachung, Winkelanalyse und Ellipsen-Fit.

### `densify(corners, step, closed)`
Füllt eine Eckpunkte-Liste zu einer gleichmäßigen Polylinie auf.

---

## sync.py — Synchronisation

### `class SyncError(Exception)`
Fehler während der Synchronisation.

### Backends (alle mit `list()`, `download()`, `upload()`, `delete()`):

| Backend | Name | Protokoll |
|---------|------|-----------|
| `FolderBackend` | Ordner | Lokales Dateisystem |
| `WebDavBackend` | Nextcloud | WebDAV (Basic Auth) |
| `GoogleDriveBackend` | Google Drive | OAuth 2.0 (GOA oder eigene Client-ID) |

### `run_sync(root, backend, busy, key)`
Zwei-Wege-Abgleich mit Zustandsdatei `.wellnotes-sync.json`.

**Regeln:**
- Nur lokal geändert → hochladen.
- Nur remote geändert → herunterladen.
- Beide geändert → lokale Version gewinnt, Remote als Konflikt-Kopie behalten.
- Auf einer Seite gelöscht → auch auf der anderen löschen (lokal in Papierkorb).
- Geöffnete Dateien werden nicht überschrieben (über `busy`-Pfade).

### `class SyncManager`
Führt Syncs im Hintergrund-Thread aus, berichtet über Callbacks an die UI.

| Eigenschaft | Bedeutung |
|-------------|-----------|
| `enabled` | Ob Sync konfiguriert ist |
| `sync(quiet=False)` | Startet Abgleich |
| `test(callback)` | Verbindung prüfen |
| `reschedule()` | Automatisches Intervall neu einplanen |

---

## settings.py — Einstellungen und Geheimnisse

### `CONFIG_DIR = ~/.config/wellnotes`
### `PATH = ~/.config/wellnotes/settings.json`

### `DEFAULTS`
Standardwerte für Bibliothek, Werkzeug-Presets, Sync (Provider, Auto, Intervall, Nextcloud, Google Drive, Ordner).

### `load()` / `save()`
Lädt/Schreibt `settings.json` (atomar, `0o600`).

### `get(section, key)` / `put(section, key, value)`
Zugriff auf Einstellungen.

### `store_secret(service, account, value)` / `lookup_secret(service, account)` / `clear_secret(...)`
Speichert/Liest Geheimnisse (libsecret Schlüsselbund, Fallback `secrets.json`).

---

## prefs.py — Einstellungsdialog

### `class PreferencesDialog(Adw.PreferencesDialog)`
Seiten: Allgemein (Bibliotheksort), Synchronisation (Provider, Nextcloud, Google Drive, Ordner), Status/Aktionen (Verbindung testen, Jetzt synchronisieren).

---

## dialogs.py — Dialoge

### `class NewNotebookDialog(Adw.Dialog)`
Titel, Format, Umschlag, Papiervorlage für neues Notizbuch.

### `class PaperDialog(Adw.Dialog)`
Papiervorlage für eine Seite oder alle Seiten ändern.

### `class PaperChooser(Gtk.Box)`
Raster mit Papier-Vorschauen und Farbwahl.

---

## tests/ — Test-Harness

### `tests/harness.py`
Kopfzeilenloser UI-Test-Runner (GTK Broadway-Backend). Ein Test-Script definiert `steps`, die alle 700 ms ausgeführt werden. `shot(name)` speichert PNGs.

### `tests/ui_tools.py`
Prüft alle Werkzeuge (Stift, Textmarker, Radierer, Formen, Lasso, Text), Undo/Redo, Seitenoperationen, Speichern, Performance pro Stiftbewegung.

### `tests/ui_features.py`
Prüft Touch-Scrollen mit Schwung, Pinch, Gesten, Text auf Linien, Größenregler, Vollbild.

### Ausführung:
```bash
gtk4-broadwayd :7 &
GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 WELLNOTES_LIBRARY=/tmp/wn-test \
  python3 tests/harness.py tests/ui_tools.py
```
