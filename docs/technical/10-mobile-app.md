# Mobile App (Flutter) — WellNotes

## 1. Übersicht

Die Android-App unter `mobile/` ist eine eigenständige Flutter-Anwendung. Sie öffnet und bearbeitet dieselben `.goodnotes`-Notizbücher wie die Linux-Version und gleicht über dieselbe Sync-Logik (Nextcloud/WebDAV) mit der Linux-App ab.

## 2. Code-Struktur (`mobile/lib/`)

| Datei | Verantwortung | Entsprechung unter Linux |
|-------|--------------|--------------------------|
| `main.dart` | App-Start, Bibliotheksort, App-Zustand | `app.py` |
| `library_screen.dart` | Bibliothek, Import, Kontextmenüs | `library.py` |
| `editor_screen.dart` | Notizbuch: Werkzeugleiste, Seiten, Autosave (Isolate), Export | `editor.py` |
| `notebook_view.dart` | Zeichenfläche: Stift/Touch/Maus, Gesten, Seiten-Caches, Werkzeuge | `canvas.py` |
| `render.dart` | Zeichnen von Papier, Strichen, Text, Bildern, PDF-Seiten | `render.py` |
| `model.dart` | Datenmodell (JSON identisch zu `model.py`) + Undo | `model.py` |
| `storage.dart` | Laden/Speichern (`.goodnotes` + `wellnotes.json`), PDF-Vorlagen | `fileformat.py` |
| `format/` | Protobuf, Apple-LZ4, tpl, GoodNotes-Container | `goodnotes.py` |
| `markdown_import.dart` | Markdown/Obsidian → PDF | `markdown.py` |
| `math.dart` | LaTeX über `flutter_math_fork`, offscreen gerendert | `mathrender.py` |
| `sync.dart` | WebDAV-Sync | `sync.py` (teilportiert) |
| `shapes.dart` | Formerkennung | `shapes.py` |
| `tools.dart` | Werkzeug-Einstellungen | `canvas.Tools` |
| `settings_screen.dart` | Einstellungen (Sync, Bibliothek) | `prefs.py` / `settings.py` |
| `paper.dart` | Papiervorlagen | `dialogs.py` |
| `widgets.dart` | Wiederverwendbare UI-Elemente | — |

## 3. Datenformat

Das JSON-Modell in `wellnotes.json` ist **identisch** zwischen Linux und Android. Beide Seiten lesen und schreiben dieselben `.goodnotes`-Dateien. Der Sync über Nextcloud funktioniert plattformübergreifend.

## 4. Unterschiede Linux ↔ Android

| Bereich | Linux | Android |
|---------|-------|---------|
| UI | GTK 4 + libadwaita | Flutter / Material |
| Sync-Backends | Nextcloud, Google Drive, Ordner | Nextcloud (WebDAV) |
| Vault-Import | Ordner direkt | Nur als ZIP (Ordner-Zugriff eingeschränkt) |
| PDF-Export | Vektor-PDF | Seiten als hochauflösende Bilder, über „Teilen“ |
| Textfelder auf PDF-Seiten | In Seitenvorlage eingebettet | Nur in `wellnotes.json` (nur in WellNotes sichtbar) |
| Stift-Hardware | Wacom, Huion, Surface-Pen etc. | S-Pen noch nicht getestet |
| Build | Python, kein Build nötig | Flutter, Gradle, JDK 21, APK |

## 5. Build (Android)

Voraussetzung: Flutter SDK, JDK 21 (Java 27 ist für Gradle zu neu).

```bash
cd mobile
JAVA_HOME=/usr/lib/jvm/java-21-openjdk flutter build apk --release --split-per-abi
```

Ergebnis:
- `wellnotes-android-arm64-v8a.apk` — für aktuelle Geräte
- `wellnotes-android-armeabi-v7a.apk` — für ältere 32-Bit-Geräte
- `wellnotes-android-universal.apk` — falls unklar (größer)

## 6. Tests (Android)

```bash
# Unit- und Widget-Tests (auf dem Rechner)
flutter test

# Integrationstests auf Gerät/Emulator
flutter test integration_test/app_test.dart -d <gerät>

# Mit --dart-define=WN_HOLD=60 bleibt die App eine Minute installiert,
# dann können gerenderte PNGs aus dem App-Speicher geholt werden.
```

## 7. Speicherort (Android)

`Android/data/io.github.wellnotes.wellnotes/files/WellNotes` (per USB erreichbar, Dateien sind normale `.goodnotes`-Dateien).

## 8. Änderungen an der Mobile-App

Die Mobile-App ist ein Port. Änderungen am Datenmodell oder Dateiformat sollten auf **beiden** Seiten (Python und Dart) synchron gehalten werden:

1. Neues Element-Feld in `model.py` → `model.dart` ergänzen.
2. Neue Serialisation in `fileformat.py` → `storage.dart` ergänzen.
3. Neues GoodNotes-Feld in `goodnotes.py` → `mobile/lib/format/` ergänzen.
4. Neue Sync-Logik in `sync.py` → `sync.dart` portieren.
