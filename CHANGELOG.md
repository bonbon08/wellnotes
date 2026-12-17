# Changelog

## 0.6.1 – 2026-12-17

- **Automatische Builds**: Bei jedem Push laufen auf GitHub alle Tests (auch die Oberflächentests), dazu werden das Arch-Paket, das Python-Paket und die Android-APKs gebaut. Ein Versions-Tag veröffentlicht das Release mit allen Dateien, aber nur, wenn alles erfolgreich war.
- **Arch-Paket direkt im Release** (`wellnotes-*.pkg.tar.zst`, mit `sudo pacman -U` installierbar).
- Android: baut wieder mit aktuellem Flutter (Android-Gradle-Plugin 9.1.1, Gradle 9.5).
- Neue Skripte: `scripts/run-tests.sh` (alle Tests), `scripts/build-arch.sh` (natives Arch-Paket aus dem aktuellen Stand), `scripts/publish-arch.sh` (Testversion ins eigene Paket-Repo).

## 0.6.0 – 2026-12-17

- **Seitenleisten-Bedienung** (alternativ, umschaltbar): Werkzeuge in einer Spalte links – oben Bibliothek und Exportieren, darunter Stift/Radierer/Textmarker, Text/Bild/Lasso, Formen/Formel/Mikrofon, dann die Einstellungen des gewählten Werkzeugs; unten geteilte Ansicht, „MD“ und „nach oben schieben“ (zurück zur Leiste oben). Seitenübersicht, Menü und Fensterknöpfe schweben oben rechts über der Seite. Umschalten im Menü (☰ → Werkzeuge in der Seitenleiste), mit dem Knopf rechts in der Werkzeugleiste oder unter Einstellungen → Bedienung.
- **Markdown-Notizen („MD“)**: Zu jedem Heft gibt es Notizen in Markdown (Strg+Umschalt+M). „Aus Heft“ übernimmt getippten und erkannten Text, „Als Seiten“ setzt die Notizen mit Formeln als neue Seiten.
- **Text in Zeilen**: Auf liniertem Papier belegt größere Schrift ganze Vielfache der Linien (die Vorgabe „Groß“ ist jetzt eine Überschrift über zwei Linien).
- **Whiteboards**: Neues Notizbuch → Whiteboard. Eine große Fläche, die beim Zeichnen nahe am rechten oder unteren Rand wächst.
- **Lernkarten**: Menü → Lernkarten. Karten von Hand anlegen, aus einer Lasso-Auswahl („Lernkarte“ im Auswahlmenü) oder mit KI erstellen lassen; Lernen mit Karteikasten (5 Fächer, fällige Karten zuerst).
- **Videos und Sprachnotizen**: Videos einfügen (mit Vorschaubild, Name und Länge) und Sprachnotizen aufnehmen (Menü oder Mikrofon in der Seitenleiste). Abspielen über „▶ Abspielen“ im Auswahlmenü. In GoodNotes und im PDF erscheint das Vorschaubild.
- **PowerPoint und Office**: .pptx, .ppt, .odp, .docx, .odt … werden mit LibreOffice in PDF-Seiten umgewandelt (Importieren oder Menü → PowerPoint / Office einfügen).
- **Eigene Schrift erstellen**: Buchstaben mit dem Stift zeichnen, als Schrift installieren und für Textfelder benutzen oder als .ttf exportieren (Menü oder Einstellungen → Schrift).
- **Zusammen bearbeiten per Web-Link**: Menü → Zusammen bearbeiten. Wer den Link hat, sieht das Heft im Browser und schreibt mit Stift, Finger oder Maus darauf, tippt Text oder radiert; Änderungen erscheinen sofort bei allen und lassen sich in WellNotes rückgängig machen. Im Heimnetz direkt über den PC, übers Internet mit einer eigenen öffentlichen Adresse (Server/Tunnel).
- **`.wellnotes`-Paket**: Export und Import einer ZIP-Datei mit `files.json`, dem `.goodnotes`-Heft, einem PDF, einer reinen Textansicht (`.md`, Bilder und Handschrift als ASCII), `Notizen/` (Markdown-Notizen, Lernkarten), `P-ascii/` und `voice/` (Sprachnotizen).
- **MCP**: neue Befehle `get_note` und `get_note_page` (Text plus PNG-Bild jeder Seite, Hefte per Name) und `add_note` (leere Seite anhängen, nur mit Schreibrecht).

- Auswahl verschieben: Die Aktionsleiste über Bildern und Formeln hängt nicht mehr. Sie wird während des Ziehens ausgeblendet und erscheint nach dem Loslassen wieder.
- **Schriften**: Eigene Schriftarten (.ttf/.otf) lassen sich unter Einstellungen → Schrift installieren und als Standardschrift für Textfelder wählen.
- **Handschrift-Erkennung (OCR)** (optional, Einstellungen): erkennt Handschrift nach dem Speichern lokal mit `tesseract`. Nichts wird ins Netz geschickt. Erkennung ist eingeschränkt.
- **KI-Zugriff per MCP**: Der Server `wellnotes-mcp` lässt KIs Hefte lesen und durchsuchen. Textfelder hinzufügen geht nur, wenn es unter Einstellungen erlaubt ist, und nie in Hefte, die gerade in WellNotes offen sind. Siehe [docs/mcp.md](docs/mcp.md).

## 0.5.0 – 2026-11-10

- **Große PDFs** (z. B. 150 MB, 189 Seiten): Speichern dauert nur noch Sekunden statt rund anderthalb Minuten, und die Datei wird nicht mehr zweimal abgelegt. Unveränderte PDF-Seiten verweisen direkt auf das Original-PDF; nur Seiten mit Textfeldern bekommen eine eigene Vorlage.
- **Import im Hintergrund**: PDFs und Bilder, die per Importieren, Drag & Drop oder aus dem Dateimanager kommen, werden in einem Hintergrund-Thread mit Fortschrittsbanner importiert. Die Oberfläche hängt dabei nicht mehr.
- **Formeln**: ∑-Knopf, Menü oder Strg+M öffnet einen LaTeX-Dialog mit Live-Vorschau und Schaltflächen für häufige Bausteine (Brüche, Wurzeln, Summen, Integrale, Vektoren, …). Die Formel wird als Bild auf die Seite gesetzt, bleibt verschieb- und skalierbar und lässt sich über das Auswahl-Menü („∑ bearbeiten“) wieder ändern.
- **Lernzettel mit KI** (optional): Kontextmenü in der Bibliothek oder Menü ☰ im Heft. Text aus PDFs und Textfeldern sowie handgeschriebene Seiten (als Bild) werden über die Anthropic-API zu einem Lernzettel mit Überschriften und LaTeX-Formeln verarbeitet und als neues Notizbuch angelegt. Dafür wird ein API-Schlüssel benötigt; er wird im Schlüsselbund gespeichert. Der Inhalt wird dabei an Anthropic gesendet.
- Text: Klickt man in eine Zeile mit bereits geschriebenem Text rechts davon, beginnt ein neues Textfeld an dieser Stelle. Nur ein Klick direkt am Ende oder auf dem Text öffnet das bestehende Textfeld.
- KI-Lernzettel mit drei Anbietern: **Anthropic (Claude)**, **OpenAI-kompatibel** (OpenAI, Mistral, LM Studio, llama.cpp-Server … mit Server-Adresse) und **Ollama** (lokal, ohne Schlüssel).
- Nextcloud: Neuer Schalter „Unsichere Verbindung erlauben“ für Server mit abgelaufenem oder selbstsigniertem Zertifikat (sonst bricht der Sync mit SSL-Fehler ab)
- GoodNotes-Export: Anhänge werden unkomprimiert abgelegt (PDFs und Bilder sind ohnehin komprimiert), das spart Zeit beim Speichern.

## 0.4.1 – 2026-10-29

- Linux: **Tabs** – mehrere Hefte gleichzeitig offen; „Zurück“ führt zur Bibliothek, ohne Hefte zu schließen
- Linux: **Geteilte Ansicht** – zwei Hefte nebeneinander, jede Hälfte mit eigenen Tabs und Werkzeugleiste; Tabs lassen sich zwischen den Hälften ziehen
- Linux: Schließen des linken Hefts in der geteilten Ansicht (bzw. Ausschalten mit Heften auf beiden Seiten) ließ die App hängen
- Linux: Keine feinen grauen Querlinien mehr auf den Seiten (Nahtstellen zwischen den GPU-Texturstreifen)
- Linux: Der Strich erscheint jetzt sofort beim Schreiben, auch bei HiDPI- und fraktionaler Skalierung (vorher erst nach dem Absetzen des Stifts)
- Linux: Stifteingaben laufen über GTKs `GestureStylus` (eigener Controller für Grafiktablett-Stifte, inklusive aller Zwischenpunkte)
- Linux: Der Live-Strich lädt pro Frame nur noch die geänderten Kacheln auf die GPU

## 0.4.0 – 2026-10-29

- **Android-App** (Flutter, `mobile/`):
  - Bibliothek, Notizbücher, Stift mit Druck und Radierer-Spitze, Textmarker, Radierer, Formen, Lasso, Text, Bilder
  - Seitenübersicht, Vollbild, Text auf Linien, Größen-Vorgaben mit Regler
  - Markdown/Obsidian-Import mit LaTeX, PDF-Import und -Export
  - Nextcloud-Sync
  - Liest und schreibt dieselben `.goodnotes`-Dateien wie die Linux-App
- Markdown: `|` in Formeln und Code innerhalb von Tabellen trennt keine Spalten mehr

## 0.3.0 – 2026-10-29

- Deutlich flüssigeres Schreiben auf schwachen Geräten:
  - Seiten als GPU-Texturen in Streifen
  - der aktuelle Strich wird inkrementell gezeichnet
  - Seiten werden im Hintergrund-Thread gerendert
  - verschobene Auswahlen werden als Textur bewegt
- Gesten:
  - Wischen oder Esc schließt kein Notizbuch mehr versehentlich; zurück geht es nur über den Knopf oder Alt+←.
  - Pinch mit gleichzeitigem Verschieben
  - Schwung beim Scrollen mit dem Finger
- Vollbildmodus (F11) mit kompakter Werkzeugleiste
- Stärken und Textgrößen: drei frei belegbare Vorgaben je Werkzeug und ein Regler für beliebige Werte; die Vorgaben werden gespeichert
- Text auf den Linien: Textfelder rasten auf liniertem, kariertem oder gepunktetem Papier auf den Linien ein
- LaTeX in Markdown:
  - `$…$` und `$$…$$` werden als Formeln gesetzt
  - Matrizen, `cases` und `aligned` werden unterstützt
- Obsidian-Bilder:
  - Bilder auf aufeinanderfolgenden Zeilen, neben Text und in Tabellenzellen werden angezeigt
  - Web-Bilder und `data:`-Bilder werden geladen
- Tabellen: Spaltenbreiten richten sich nach dem längsten Wort, Wörter werden nicht mehr mitten im Wort getrennt
- Tests: `tests/` mit einem Headless-Testlauf für alle Werkzeuge und die neuen Funktionen

## 0.2.0 – 2026-10-28

- Synchronisation mit Nextcloud/WebDAV, Google Drive (GNOME Online-Konten oder eigene OAuth-Client-ID) und beliebigen Ordnern, in beide Richtungen und mit Konfliktkopien
- Import von Obsidian-Vaults, Markdown-Ordnern (Logseq, Joplin …) und Notion-ZIP-Exporten
- Obsidian-Syntax: Wikilinks, Einbettungen (Bilder, Notizen, Abschnitte, PDFs), Callouts, Markierungen, Tags, Kommentare, Fußnoten, Formeln
- Einstellungsdialog mit Bibliotheksort und Sync-Optionen; Passwörter liegen im Schlüsselbund
- Behoben: Bei manchen Stiften und Mäusen erzeugten fehlerhafte Zwischenpunkte Linien zur oberen linken Ecke
- Arch-Linux-PKGBUILD, AppStream-Metadaten, Dokumentation

## 0.1.0

- Erste Version: Bibliothek, Notizbücher, Stift mit Druck, Textmarker, Radierer, Formen, Lasso, Text, Bilder
- `.goodnotes` lesen und schreiben, PDF- und Markdown-Import, PDF-Export
