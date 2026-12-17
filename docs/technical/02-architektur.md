# Architektur — WellNotes

## 1. Modulübersicht (Python, `wellnotes/`)

| Datei | Verantwortung | Öffentliche API |
|-------|--------------|-----------------|
| `app.py` | `Adw.Application`, Hauptfenster, Navigation, Datei öffnen, Sync-Anbindung | `Application`, `Window`, `APP_ID`, `main()` |
| `library.py` | Bibliothek: Ordner, Covers, Suche, Import, Hintergrund-Import, Kontextmenüs, Export PDF | `Library`, `library_root()`, `unique_path()` |
| `editor.py` | Notizbuch-Seite: Werkzeugleiste, Seitenleiste, Auswahlmenü, Autosave (Thread), Export | `Editor`, `Swatch`, `Dot`, `SizeControl`, `PEN_COLORS`, `HL_COLORS`, `SIZES` |
| `canvas.py` | Zeichenfläche: Scrollen/Zoomen, Seiten-Caches, Stift/Touch-Eingabe, Radierer, Lasso, Textfelder | `NotebookCanvas`, `Tools`, `render_snapshot()` |
| `render.py` | Cairo-Rendering: Papier, Striche (druckabhängig), Bilder, PDF-Seiten, PDF-Export, Thumbnails | `ResourceCache`, `draw_background()`, `draw_element()`, `page_surface()`, `export_pdf()`, `page_template_pdf()` |
| `model.py` | Dokument/Seite/Elemente (`Stroke`, `Image`, `Text`), Undo/Redo über Element-Snapshots | `Document`, `Page`, `Stroke`, `Image`, `Text`, `Background`, `new_id()` |
| `fileformat.py` | Laden/Speichern (`.goodnotes` + `wellnotes.json`), Importe (PDF, Markdown, Bild) | `load()`, `save()`, `new_notebook()`, `pdf_pages()`, `markdown_pages()`, `import_file()` |
| `goodnotes.py` | GoodNotes-Container: Protobuf-Codec, Apple-LZ4, tpl, Lesen/Schreiben | `read_goodnotes()`, `write_goodnotes()`, `decode_stroke_path()`, `encode_stroke_path()`, `GN_SCALE` |
| `markdown.py` | Markdown/Obsidian-Parser + Pango-Typesetter nach PDF | `typeset_pdf()`, `parse_blocks()`, `inline_markup()`, `Resolver`, `load_image_bytes()` |
| `mathrender.py` | LaTeX-Formeln (Matplotlib mathtext + eigenes Layout für Matrizen, cases, aligned) | `layout()`, `display()`, `available()`, `Box` |
| `importers.py` | Vault-/Ordner-/Notion-ZIP-Import im Hintergrund | `import_folder()`, `import_zip()`, `collect()` |
| `shapes.py` | Formerkennung (Douglas-Peucker, Ellipsen-Fit) | `recognize()`, `densify()` |
| `sync.py` | Sync-Engine (Zustandsdatei, Konflikte) und Backends: WebDAV, Google Drive, Ordner | `SyncManager`, `run_sync()`, `FolderBackend`, `WebDavBackend`, `GoogleDriveBackend` |
| `settings.py` | `settings.json` und Schlüsselbund (libsecret) | `load()`, `save()`, `get()`, `put()`, `store_secret()`, `lookup_secret()` |
| `prefs.py` | Einstellungsdialog (Bibliothek, Synchronisation) | `PreferencesDialog` |
| `dialogs.py` | Neues Notizbuch (auch Whiteboard), Papiervorlage, Formel, KI-Dialog, Web-Link-Freigabe | `NewNotebookDialog`, `PaperDialog`, `PaperChooser`, `FormulaDialog`, `StudySheetDialog`, `CollabDialog` |
| `media.py` | Videos und Sprachnotizen (Vorschaubilder, Aufnahme mit GStreamer), Office → PDF (LibreOffice) | `video_poster()`, `audio_poster()`, `Recorder`, `office_to_pdf()` |
| `cards.py` | Lernkarten: Karteikasten-Logik und Dialog | `CardsDialog`, `new_card()`, `answer()`, `due_cards()` |
| `fontmaker.py` | Eigene Schrift: Striche → TrueType (fontTools), Projekte speichern | `build_font()`, `install()`, `outline()` |
| `fontdialog.py` | Dialog zum Zeichnen der Buchstaben | `FontCreatorDialog`, `GlyphPad` |
| `collab.py` + `web/collab.html` | Web-Link zum gemeinsamen Bearbeiten: HTTP-Server (Standardbibliothek), Long-Polling, Browser-Oberfläche | `CollabSession` |
| `wellformat.py` | `.wellnotes`-Paket (Export/Import), Textansicht mit ASCII-Bildern | `export_doc()`, `import_doc()`, `markdown_view()`, `ascii_art()` |
| `pageimages.py` | Seiten als PNG für den MCP-Server (auch als eigener Prozess) | `render_pages()` |
| `__init__.py` | Paket-Marker, Version | `__version__` |

## 2. Android-App (`mobile/lib/`)

| Datei | Verantwortung |
|-------|--------------|
| `main.dart` | App-Start, Bibliotheksort, App-Zustand |
| `library_screen.dart` | Bibliothek, Import, Kontextmenüs |
| `editor_screen.dart` | Notizbuch: Werkzeugleiste, Seiten, Autosave (Isolate), Export |
| `notebook_view.dart` | Zeichenfläche: Stift/Touch/Maus, Gesten, Seiten-Caches, Werkzeuge |
| `render.dart` | Zeichnen von Papier, Strichen, Text, Bildern, PDF-Seiten |
| `model.dart` | Datenmodell (JSON identisch zu `wellnotes/model.py`) + Undo |
| `storage.dart` | Laden/Speichern (`.goodnotes` + `wellnotes.json`), PDF-Vorlagen |
| `format/` | Protobuf, Apple-LZ4, tpl, GoodNotes-Container (Port von `goodnotes.py`) |
| `markdown_import.dart` | Markdown/Obsidian → PDF |
| `math.dart` | LaTeX über `flutter_math_fork`, offscreen gerendert |
| `sync.dart` | WebDAV-Sync (Port von `sync.py`) |

## 3. Datenfluss (Linux-Desktop)

```
Bibliothek (library.py)
    ├─ öffnet Dokument → fileformat.load() → .goodnotes ZIP + wellnotes.json
    └─ importiert Datei → fileformat.import_file() → Document

Document (model.py)
    ├─ Pages[] mit Background + Elemente (Stroke/Image/Text)
    ├─ Undo/Redo-Stack (Snapshot der Seiten)
    └─ Serialisation: to_json() / from_json()

Editor (editor.py) + Canvas (canvas.py)
    ├─ Nutzereingabe (Stift/Touch/Maus) → neue Elemente
    ├─ Document.begin()/commit() → Undo-Snapshot
    ├─ Autosave alle 1,5 s (Thread) → fileformat.save()
    └─ Rendering: Renderer-Thread → Cairo → GPU-Texturen (canvas.py)

Rendering (render.py + canvas.py)
    ├─ Seite wird als Bitmap in Zoom-Auflösung gerendert (max. ~10 MP)
    ├─ In Streifen zu 256 Zeilen als Gdk.Texture an die GPU
    ├─ Live-Ink-Ebene während des Schreibens (inkrementell)
    └─ PDF-Export: Vektor-PDF via Cairo PDFSurface

Sync (sync.py)
    ├─ Zustandsdatei .wellnotes-sync.json (letzte erfolgreiche Synchronisation)
    ├─ Backends: Folder, WebDAV (Nextcloud), Google Drive
    └─ Zwei-Wege-Abgleich mit Konfliktkopien
```

## 4. Wichtige Designentscheidungen

### 4.1 Seiten-Einheiten
Alle Koordinaten liegen in **GoodNotes-Seiten-Einheiten** (PDF-Punkte × 11/6). A4 ist damit 1091,35 × 1543,46. Import und Export benötigen keine Umrechnung.

### 4.2 Unveränderliche Elemente
Elemente werden nach dem Anlegen nicht mehr verändert. Verschieben, Umfärben und Radieren erzeugen neue Objekte. Undo speichert deshalb nur Listen-Snapshots der betroffenen Seiten (max. 200 Einträge).

### 4.3 Rendering-Optimierung (für schwache Tablets)
- Jede Seite wird in einem Hintergrund-Thread als Bitmap in Zoom-Auflösung gerendert.
- Die Bitmap wird in Streifen zu 256 Zeilen als `Gdk.Texture` an die GPU gegeben. Die GPU skaliert beim Zoomen.
- Neue Striche und Radierer-Änderungen werden direkt in die Bitmap gemalt; nur betroffene Streifen werden neu hochgeladen.
- Der Strich während des Schreibens wird segmentweise in eine eigene Ebene gezeichnet.
- Auswahlen werden beim Verschieben einmal als Textur gerendert.

### 4.4 Eingabe
Ein `Gtk.GestureDrag` für alle Geräte. Die Geräteklasse (Stift, Touch, Maus) und der Werkzeugtyp (Radierer-Spitze) entscheiden über die Aktion. Zwischengespeicherte Bewegungspunkte werden nur verwendet, wenn sie plausibel liegen.

### 4.5 Markdown-Import
Markdown wird zu einem PDF gesetzt und wie ein importiertes PDF als Seitenhintergrund verwendet. Dadurch ist es beschreibbar und landet sauber im `.goodnotes`-Export.

### 4.6 Speichern in Thread
Speichern läuft in einem Thread auf einer Momentaufnahme des Dokuments (eigene `ResourceCache`-Instanz, keine geteilten Poppler-Objekte).

## 5. Abhängigkeiten zwischen Modulen

```
app.py  → library.py, editor.py, workspace.py (in app.py), sync.py, settings.py, fileformat.py, canvas.py
library.py → fileformat.py, dialogs.py, model.py, render.py (export_pdf)
editor.py → fileformat.py, render.py, canvas.py, dialogs.py, settings.py, model.py
canvas.py → render.py, shapes.py, model.py
render.py → goodnotes.py (GN_SCALE), cairo, Pango, Poppler
fileformat.py → goodnotes.py, model.py, render.py
goodnotes.py → (keine internen Abhängigkeiten, reiner Codec)
sync.py → settings.py, __version__
markdown.py → mathrender.py, render.py
mathrender.py → (matplotlib optional, Rsvg)
importers.py → fileformat.py, markdown.py
shapes.py → (keine)
settings.py → GLib, Secret (optional)
```
