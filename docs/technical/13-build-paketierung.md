# Build & Paketierung — WellNotes

## 1. Linux-Desktop-App (Python)

Es gibt **keinen separaten Build-Schritt**. Die Anwendung wird direkt aus dem Quellbaum gestartet:

```bash
./bin/wellnotes          # Quellbaum
python3 -m wellnotes     # gleichwertig
```

`bin/wellnotes` setzt `PYTHONPATH` auf das Projekt-Root und führt `python3 -m wellnotes` aus.

### 1.1 Python-Wheel bauen

```bash
python -m build --wheel --no-isolation
```

Erzeugt ein Wheel unter `dist/`. Das Paket nutzt `setuptools` (siehe `pyproject.toml`).

### 1.2 Arch Linux (PKGBUILD)

```bash
cd packaging/arch
makepkg -si          # baut und installiert
```

Das PKGBUILD baut die veröffentlichte Version aus dem GitHub-Release und installiert:
- den Starter `wellnotes`
- den Menüeintrag und das Icon
- die Dateizuordnung für `.goodnotes`
- die AppStream-Metadaten

### 1.3 Benutzer-Installation (ohne Paket-Manager)

```bash
./install.sh
```

Installiert für den aktuellen Benutzer:
- Starter: `~/.local/bin/wellnotes`
- Desktop-Eintrag: `~/.local/share/applications/`
- Icon: `~/.local/share/icons/hicolor/scalable/apps/`
- MIME-Type: `~/.local/share/mime/packages/`

### 1.4 Daten-Dateien (`data/`)

| Datei | Zweck |
|-------|-------|
| `io.github.wellnotes.WellNotes.desktop` | Desktop-Eintrag |
| `io.github.wellnotes.WellNotes.svg` | App-Icon |
| `io.github.wellnotes.WellNotes.metainfo.xml` | AppStream-Metadaten |
| `wellnotes-mime.xml` | MIME-Type für `.goodnotes` |

---

## 2. Android-App (Flutter)

### 2.1 Voraussetzungen

- Flutter SDK (stabiler Channel)
- JDK 21 (Java 27 ist für Gradle zu neu)
- Android SDK mit Build-Tools

### 2.2 APK bauen

```bash
cd mobile
JAVA_HOME=/usr/lib/jvm/java-21-openjdk flutter build apk --release --split-per-abi
```

Ergebnis unter `mobile/build/app/outputs/flutter-apk/`:
- `wellnotes-android-arm64-v8a.apk` — für aktuelle Geräte (empfohlen)
- `wellnotes-android-armeabi-v7a.apk` — für ältere 32-Bit-Geräte
- `wellnotes-android-universal.apk` — für alle ABIs (größer)

### 2.3 Installation

APK auf das Gerät kopieren und installieren („Installation aus unbekannten Quellen“ erlauben). Android 7 oder neuer erforderlich.

---

## 3. Release-Checkliste

1. Version erhöhen:
   - `wellnotes/__init__.py` — `__version__`
   - `packaging/arch/PKGBUILD` — `pkgver`
   - `data/io.github.wellnotes.WellNotes.metainfo.xml`
2. `CHANGELOG.md` ergänzen.
3. Änderungen commiten und taggen:
   ```bash
   git tag vX.Y.Z
   git push --tags
   ```
4. GitHub-Release anlegen:
   ```bash
   gh release create vX.Y.Z
   ```
5. Arch Linux: Prüfsumme und .SRCINFO aktualisieren:
   ```bash
   cd packaging/arch
   updpkgsums            # oder makepkg -g
   makepkg --printsrcinfo > .SRCINFO
   ```
6. Android APKs bauen und an das Release anhängen.

---

## 4. Abhängigkeiten für die Entwicklung

### Linux (alle über Distribution)

```bash
# Arch Linux
sudo pacman -S python-gobject python-cairo gtk4 libadwaita poppler-glib python-matplotlib

# Fedora
sudo dnf install python3-gobject python3-cairo gtk4 libadwaita poppler-glib

# Debian/Ubuntu
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-poppler-0.18
```

Optional: `gtk4-broadwayd` für kopfzeilenlose UI-Tests.

### Android

- Flutter SDK
- JDK 21
- Android SDK
