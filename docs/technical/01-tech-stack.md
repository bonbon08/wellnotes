# Tech Stack — WellNotes

## 1. Linux-Desktop-App (Python)

| Schicht | Technologie | Version | Zweck |
|---------|-------------|---------|-------|
| Sprache | **Python** | ≥ 3.10 | Hauptlogik, UI, Dateiformat, Rendering, Sync |
| UI-Toolkit | **PyGObject** (GTK 4 + libadwaita) | GTK 4, libadwaita ≥ 1.5 | Fenster, Buttons, Tabs, Sidebar, Dialoge, Einstellungen |
| 2D-Zeichnung | **pycairo** | — | Cairo-Zeichnung auf Oberflächen, PDF-Seiten, PDF-Export, Texturen |
| Textsatz | **Pango / PangoCairo** | — | Markdown-Textsatz, Schriftausrichtung, Inline-Formeln |
| PDF-Rendering | **Poppler-GLib** | 0.18 | Importierte PDF-Seiten als Seitenhintergrund rendern |
| Bilddekodierung | **GdkPixbuf** | 2.0 | PNG/JPEG/etc. Dekodierung in Cairo-Oberflächen |
| SVG (Formeln) | **librsvg / Rsvg** | 2.0 | Mathematik-Formeln als SVG rendern (via mathrender.py) |
| LaTeX-Formeln | **Matplotlib** (mathtext) | optional | Formeln wie `$\frac{a}{b}$`, Matrizen, `cases`, `aligned` |
| Schlüsselbund | **libsecret / Secret API** | — | Passwörter und OAuth-Tokens sicher speichern (GNOME Keyring, KWallet) |
| Fallback-Schlüsselbund | JSON-Datei | `~/.config/wellnotes/secrets.json` | Nur lesbar für den eigenen Nutzer (`0o600`) |
| Build | **setuptools** | ≥ 61 | Python-Paket, Wheel, Einstiegspunkt `wellnotes = wellnotes.app:main` |

### Abhängigkeiten (Distribution-Pakete)

Es werden **keine** PyPI-Pakete benötigt. Alles kommt aus der Linux-Distribution:

- `python3-gobject` / `python3-cairo` (PyGObject, pycairo)
- `gtk4`, `libadwaita-1`
- `poppler-glib` (gir1.2-poppler-0.18)
- `librsvg` (gir1.2-rsvg-2.0)
- optional: `python3-matplotlib` für LaTeX-Formeln
- optional: `libsecret` / `gnome-online-accounts` für Passwörter und Google Drive

### Konfigurations- und Datenorte

| Was | Pfad | Umgebungsvariable |
|-----|------|-------------------|
| Bibliothek (Notizbücher) | `~/Dokumente/WellNotes` | `WELLNOTES_LIBRARY` |
| Einstellungen | `~/.config/wellnotes/settings.json` | — |
| Passwörter/Tokens | Schlüsselbund oder `~/.config/wellnotes/secrets.json` | — |
| Sync-Zustand | `.wellnotes-sync.json` im Bibliotheksordner | — |

---

## 2. Mobile App (Android)

| Schicht | Technologie | Version | Zweck |
|---------|-------------|---------|-------|
| Sprache | **Dart** | Flutter SDK | UI, Logik, Dateiformat, Rendering, Sync |
| UI-Framework | **Flutter** | stabil | Material-UI, Gesten, Canvas-Zeichnung |
| PDF-Rendering | **pdfrx** | — | PDF-Seiten als Hintergrund |
| Mathematik | **flutter_math_fork** | KaTeX-Syntax | LaTeX-Formeln offline gerendert |
| Protobuf | Eigenimplementierung | — | `.goodnotes`-Container lesen/schreiben (Port von `goodnotes.py`) |
| Apple-LZ4 / tpl | Eigenimplementierung | — | Strichgeometrie dekodieren/kodieren |
| Sync | WebDAV-Backend (Dart-Port) | — | Nextcloud-Synchronisation (Teilport von `sync.py`) |
| Speicherort | `Android/data/io.github.wellnotes.wellnotes/files/WellNotes` | — | Interner App-Speicher, per USB erreichbar |
| Build | Gradle, JDK 21 | — | APK (arm64-v8a, armeabi-v7a, universal) |

### Abhängigkeiten Android

Siehe `mobile/pubspec.yaml`. Wichtige Pakete: `flutter`, `pdfrx`, `flutter_math_fork`, `path_provider`, `shared_preferences`, `flutter_secure_storage`, `http`.

---

## 3. Unterstützte Plattformen

- **Linux:** x86_64, aarch64 (Wayland und X11). Stift-Eingabe über GTK 4 (libinput, Wacom-Treiber).
- **Android:** Android 7 (API 24) und neuer. ARM64 und ARM32.
- **Keine** offizielle Windows- oder macOS-Unterstützung (GTK 4 unter macOS möglich, aber nicht getestet).
