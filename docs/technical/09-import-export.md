# Import & Export — WellNotes

## 1. Import

Übernimmt Dateien aus anderen Formaten in WellNotes-Notizbücher (`.goodnotes`). Die Quelldateien werden **nicht verändert**.

### 1.1 Unterstützte Quellen

| Quelle | Importweg | Ergebnis |
|--------|-----------|----------|
| PDF | Importieren… / Drag & Drop | Notizbuch, jede PDF-Seite wird beschreibbarer Hintergrund |
| Markdown (`.md`) | Importieren… / Drag & Drop | Typografisch gesetzt, beschreibbar wie PDF |
| Bild (PNG, JPG, …) | Importieren… / Drag & Drop | Notizbuch mit Bild auf erster Seite |
| `.goodnotes` | Importieren… / Drag & Drop | Wird in die Bibliothek kopiert |
| Obsidian-Vault, Logseq, Joplin, Markdown-Ordner | `+` → „Obsidian-Vault / Markdown-Ordner…“ oder Ordner ziehen | Ordnerstruktur wird übernommen, jede Notiz wird ein Notizbuch |
| Notion | ZIP-Export („Markdown & CSV“) importieren | Wie Markdown-Ordner; Notion-IDs werden aus Namen entfernt |

### 1.2 Import-Code (`fileformat.py`)

- `import_file(path)` — Erstellt ein `Document` aus PDF, Markdown oder Bild.
- `pdf_pages(doc, data)` — Rendert jede PDF-Seite als Hintergrund (`Background("pdf", …)`).
- `markdown_pages(doc, text, base_dir, size, resolver)` — Setzt Markdown als PDF-Seiten via `markdown.typeset_pdf`.
- `image_page(doc, data, like)` — Erstellt eine Seite mit einem Bild als Hintergrund.

### 1.3 Markdown/Obsidian-Unterstützung (`markdown.py`)

**Grundlagen:** Überschriften, Fett/Kursiv/Durchgestrichen, Code, Links, Listen (auch verschachtelt), Aufgabenlisten, Zitate, Codeblöcke, Tabellen, Trennlinien.

**Obsidian-Erweiterungen:**
- `[[Notiz]]`, `[[Notiz|Alias]]`, `[[Notiz#Überschrift]]` — Wikilinks
- `![[bild.png]]`, `![[bild.png|300]]` — Bild-Embeds (vom Vault gesucht)
- `![[Notiz]]`, `![[Notiz#Abschnitt]]` — Inhalt/Abschnitt einbetten (max. 3 Ebenen verschachtelt)
- `![[skript.pdf]]` — PDF-Seiten werden an die Notiz angehängt
- `> [!note] Titel` — Callouts in passenden Farben
- `==Markierung==`, `#tags`, `[^1]` — Markierungen, Tags, Fußnoten
- `%%Kommentare%%` — Ausgeblendet, ebenso YAML-Frontmatter

**LaTeX:** `$…$` und `$$…$$`, unterstützt durch `mathrender.py` (Matplotlib mathtext). Fehlt Matplotlib, wird der Quelltext kursiv angezeigt.

### 1.4 Bulk-Import (`importers.py`)

- `import_folder(src_dir, dest_parent, name, progress, cancelled)` — Importiert einen Ordnerbaum im Hintergrund. Fortschritt über `progress(done, total, current)`.
- `import_zip(path, dest_parent, name, progress, cancelled)` — Entpackt ZIP (inkl. verschachtelter Part-N.zip von Notion) und importiert den Inhalt.
- `collect()` — Listet importierbare Dateien (ignoriert `.obsidian`, `.git`, `node_modules`, `logseq`, `_resources`).
- PDFs, die in Notizen eingebettet sind (`![[…pdf]]`), werden nicht separat importiert, sondern als Teil der Notiz behandelt.

### 1.5 Import-UI (`library.py`)

- `import_dialog()` — Einzeldatei-Import.
- `import_folder_dialog()` — Ordner-Import.
- `import_bulk(path)` — Hintergrund-Import mit Fortschrittsbanner und Abbruch-Möglichkeit.
- `import_paths(paths, open_single)` — Mehrere Pfade auf einmal.
- Drag & Drop auf das Bibliotheks-Fenster (`Gtk.DropTarget`).

---

## 2. Export

### 2.1 Als PDF (Vektor)

**UI:** `editor.export_pdf()`, `library.export_pdf()`.

**Code:** `render.export_pdf(doc, res, path, pages=None)`.

- Vektor-PDF in Originalgröße (GoodNotes-Einheiten → PDF-Punkte durch Teilung durch `GN_SCALE`).
- Handschrift und Text bleiben scharf (keine Rasterisierung).
- Jede Seite erhält ihre eigene Größe im PDF.

### 2.2 Als `.goodnotes`

**UI:** `editor.export_goodnotes()`.

**Code:** `fileformat.save(doc, path, res)`.

- Schreibt einen echten GoodNotes-Container (ZIP mit Protobuf-Index, Notizen, Anhängen, Thumbnail).
- Zusätzlich: `wellnotes.json` mit verlustfreiem WellNotes-Modell (Druckverläufe, Textfelder, Werkzeugtypen).
- `gn_signature` = SHA-1 von `index.events.pb`. Wird GoodNotes die Datei ändern, stimmt die Signatur nicht mehr und WellNotes re-importiert beim nächsten Laden aus den GoodNotes-Daten.

---

## 3. Dateiformat-Details

Siehe auch [Dateiformat](05-dateiformat.md) und die [reverse-engineered Spezifikation](../goodnotes-format.md).

### 3.1 `.goodnotes`-Container

ZIP-Archiv mit:

| Pfad | Inhalt |
|------|--------|
| `schema.pb` | `{1: 24}` |
| `index.events.pb` | Protobuf-Records (Dokument, Seiten, Ebenen, Anhänge, Notizen) |
| `index.notes.pb` | Verzeichnis der Notiz-Dateien |
| `index.attachments.pb` | Verzeichnis der Anhänge |
| `index.search.pb` | Suchindex (wird ignoriert) |
| `notes/<id>` | Elemente einer Seite |
| `attachments/<id>` | Rohdateien (PDF, Bilder) |
| `thumbnail.jpg` | Vorschaubild |
| `wellnotes.json` | WellNotes-Verlustfrei-Metadaten (zusätzlich zu GoodNotes) |

### 3.2 `wellnotes.json`

Enthält das komplette WellNotes-Dokument-Modell (`Document.to_json()`), plus:

- `gn_signature` — SHA-1 der `index.events.pb` für Veränderungserkennung.
- `attachments` — Sortierte Liste der verwendeten Anhangs-IDs.

### 3.3 Seitenvorlagen

Jede Seite erhält ein einseitiges PDF (`page_template_pdf`) mit Hintergrund + Textfeldern. Dieses PDF wird als Anhang im Container gespeichert und von GoodNotes als Seitenhintergrund verwendet. Textfelder sind in GoodNotes sichtbar, aber nicht editierbar.

---

## 4. Änderungen am Import/Export

### Neuen Import-Typ hinzufügen

1. **Endung in `library.IMPORT_EXTS`** eintragen (oder in `import_dialog` Filter ergänzen).
2. **In `fileformat.import_file()`** einen neuen `elif`-Zweig für die Endung hinzufügen.
3. **Für Bulk-Import:** `importers.collect()` erweitert (neue Dateiendung) und `import_folder()` den neuen Zweig behandeln.

### Neuen Export-Format hinzufügen

1. **In `editor.py`** eine neue Action und einen Menü-Eintrag hinzufügen (z. B. `ed.export-neu`).
2. **Export-Funktion** schreiben, die `self._snapshot()` oder `self.doc` serialisiert und in die Datei schreibt.
3. Optional: In `fileformat.py` eine Save-Variante ergänzen.
