# Technische Dokumentation — WellNotes

**Version:** 0.4.1  
**Sprache:** Deutsch  
**Zielgruppe:** Entwickler, Mitwirkende, Power-User

WellNotes ist eine handschriftliche Notizen-App für Linux (native GTK 4 / libadwaita) und Android (Flutter). Sie liest und schreibt `.goodnotes`-Dateien (GoodNotes 6, Schema 24) und bietet Stift-, Touch- und Tastaturbedienung.

## Inhaltsverzeichnis

1. [Tech Stack](01-tech-stack.md) — verwendete Technologien, Abhängigkeiten, Versionen
2. [Architektur](02-architektur.md) — Modulübersicht, Datenfluss, wichtige Designentscheidungen
3. [Modulreferenz](03-modulreferenz.md) — jede Python-Datei im Detail (Klassen, Methoden, API)
4. [Datenmodell](04-datenmodell.md) — Dokument, Seite, Elemente, Undo/Redo
5. [Dateiformat](05-dateiformat.md) — `.goodnotes`-Container, `wellnotes.json`, GoodNotes-Kompatibilität
6. [Rendering-Pipeline](06-rendering.md) — Cairo, GPU-Texturen, Seiten-Caches, PDF-Export
7. [Eingabe & Interaktion](07-eingabe.md) — Stift, Touch, Maus, Gesten, Werkzeuge, Auswahl
8. [Synchronisation](08-synchronisation.md) — WebDAV/Nextcloud, Google Drive, Ordner, Konfliktlösung
9. [Import & Export](09-import-export.md) — PDF, Markdown/Obsidian, Bilder, `.goodnotes`, PDF-Export
10. [Mobile App (Flutter)](10-mobile-app.md) — Android-App, Code-Port, Unterschiede
11. [Testen](11-testen.md) — UI-Tests mit Broadway, Harness, Testschreiben
12. [Code ändern & erweitern](12-entwicklung.md) — Neues Werkzeug, neues Papier, neues Sync-Backend, Release
13. [Build & Paketierung](13-build-paketierung.md) — Python-Wheel, Arch Linux PKGBUILD, Android APK

> **Hinweis:** Das [Benutzerhandbuch](../benutzerhandbuch.md) richtet sich an Endnutzer. Diese technische Doku richtet sich an Entwickler, die den Code verstehen oder verändern wollen.
