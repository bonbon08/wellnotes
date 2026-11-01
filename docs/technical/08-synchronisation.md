# Synchronisation — WellNotes

## 1. Übersicht

Die Synchronisation lebt in `wellnotes/sync.py`. Sie gleicht die Bibliothek (alle `.goodnotes`-Dateien und Ordner) mit einem Remote ab: Nextcloud/WebDAV, Google Drive oder einem lokalen Ordner. Der Abgleich ist **zweistufig** (beidirektional) und verwendet eine Zustandsdatei, um Änderungen auf beiden Seiten unterscheiden zu können.

## 2. Zustandsdatei

Pfad: `<Bibliothek>/.wellnotes-sync.json`

Format:
```json
{
  "key": "<Backend-Kennung>",
  "files": {
    "Notizbuch.goodnotes": {"l": "mtime-size", "r": "etag"},
    "Unterordner/Notizbuch2.goodnotes": {"l": "…", "r": "…"}
  },
  "last": 1234567890.123
}
```

- `key`: Identifiziert das konfigurierte Backend (Server, Benutzer, Ordner). Wechselt der Provider, wird der Zustand zurückgesetzt (frischer Sync).
- `files`: Letzt bekannter lokaler (`l`) und entfernter (`r`) Versions-Identifier pro Datei.
- `last`: Zeitstempel des letzten erfolgreichen Syncs.

## 3. Versionen

- **Lokal:** `"mtime_ns-size"` (z. B. `"1234567890123456789-4096"`).
- **Remote (WebDAV):** `ETag` oder `getlastmodified`.
- **Remote (Google Drive):** `md5Checksum` oder `modifiedTime`.
- **Remote (Ordner):** Gleich wie lokal.

Zwei Dateien gelten als identisch, wenn ihre Versionen gleich sind.

## 4. Backends

Alle Backends implementieren das Interface:

| Methode | Rückgabe | Bedeutung |
|---------|----------|-----------|
| `list()` | `{rel: version}` | Alle `.goodnotes`-Dateien rekursiv |
| `download(rel, dest)` | — | Datei herunterladen |
| `upload(rel, src) -> version` | `str` | Datei hochladen, neue Version zurück |
| `delete(rel)` | — | Datei entfernen |

### 4.1 FolderBackend (Ordner)

Lokales Dateisystem. Atomares Hochladen über Temp-Datei + `os.replace`. Löschung über `Gio.File.trash()` (Papierkorb) mit Fallback `os.unlink`.

### 4.2 WebDavBackend (Nextcloud)

- Protokoll: WebDAV über HTTP(S), Basic Auth mit App-Passwort.
- Pfad: `<Server>/remote.php/dav/files/<Benutzer>/<Ordner>` oder volle URL wenn `/remote.php/` bereits enthalten.
- `ensure_root()`: Erstellt den Sync-Ordner auf dem Server, falls nicht vorhanden (`MKCOL`).
- `list()`: Rekursives `PROPFIND` mit `Depth: 1`, ignoriert versteckte Segmente (`.…`).
- `upload()`: `PUT` mit `Content-Type: application/zip`. ETag aus Antwort-Header oder Nachfrage per `PROPFIND`.

### 4.3 GoogleDriveBackend (Google Drive)

- Authentifizierung: GNOME Online Accounts (GOA) oder eigene OAuth-Client-ID (Desktop-App, PKCE).
- Scope: `drive.file` (nur selbst angelegte Dateien).
- Ordner `WellNotes` wird bei Bedarf erstellt.
- Hochladen: `POST` multipart (neu) oder `PATCH` media (existierend).
- Löschung: Datei in den Papierkorb (`trashed: true`).

### 4.4 Backend-Erstellung (`make_backend`)

Liest `settings.get("sync")` und instantiiert das passende Backend. Liefert `None` bei Provider `"none"`.

## 5. Sync-Engine (`run_sync`)

Der Abgleich läuft für jede Datei, die lokal, remote oder im Zustand bekannt ist:

| Situation | `st` (Zustand) | Aktion |
|-----------|----------------|--------|
| Lokal + Remote, identisch | beliebig | Zustand aktualisieren, nichts tun |
| Lokal + Remote, unterschiedlich | `None` | Vergleich herunterladen; bei Gleichheit zustand speichern, sonst Konflikt |
| Lokal + Remote, unterschiedlich | vorhanden | Nur lokal geändert → hochladen. Nur remote → herunterladen (außer geöffnet). Beide → Konflikt |
| Nur lokal | vorhanden und `l` unverändert | Löschen (lokal in Papierkorb) |
| Nur lokal | sonst | Hochladen |
| Nur remote | vorhanden und `r` unverändert | Remote löschen |
| Nur remote | sonst | Herunterladen |
| Weder noch | — | Aus Zustand entfernen |

### Konfliktlösung

Bei Änderungen auf beiden Seiten gewinnt die **lokale Version**. Die Remote-Version wird als Kopie mit Suffix gespeichert:

```
<Name> (Konflikt 2024-01-15 1430).goodnotes
```

Diese Kopie wird auf **beiden** Seiten (lokal und remote) abgelegt, damit nichts verloren geht.

### Geöffnete Dateien

Der Aufrufer übergibt `busy` (frozenset absoluter Pfade). Dateien, die gerade geöffnet sind, werden nicht von außen überschrieben (`res.skipped`). Sie werden nach dem Schließen (`editor.close()` → `app.on_editor_closed` → `sync.sync()`) nachgeholt.

## 6. SyncManager

`SyncManager(root_fn, busy_fn, on_state)` verwaltet den Sync im Hintergrund:

| Eigenschaft / Methode | Bedeutung |
|-----------------------|-----------|
| `enabled` | Ob ein Provider konfiguriert ist |
| `sync(quiet=False)` | Startet Abgleich (Thread), ruft `on_state(running, message, error)` |
| `test(callback)` | Verbindung prüfen (`callback(ok, message)`) |
| `reschedule()` | Automatisches Intervall neu einplanen |
| `last` | Zeitstempel des letzten Syncs |
| `last_error` | Letzte Fehlermeldung |

**Ablauf:**
1. `sync()` prüft `enabled`, ob schon ein Sync läuft (`pending` merken).
2. Hintergrund-Thread: `make_backend()` → `run_sync(root, backend, busy, key)`.
3. Ergebnis über `GLib.idle_add(done, ...)` zurück auf den Haupt-Thread.
4. `on_state(False, message, error)` meldet Status an UI (Library-Button, Prefs-Dialog).
5. Falls `pending`, wird sofort ein weiterer Sync gestartet.

**Automatischer Sync:** Wenn `settings.get("sync", "auto")` wahr, wird alle `interval` Minuten (Standard 5) ein stiller Sync (`quiet=True`) ausgelöst. Fehler werden nur einmal angezeigt, bis sich der Fehler ändert.

## 7. Einstellungen (Sync)

In `prefs.py` (PreferencesDialog) und `settings.py`:

| Schlüssel | Typ | Standard | Bedeutung |
|-----------|-----|----------|-----------|
| `sync.provider` | `str` | `"none"` | `"none" \| "nextcloud" \| "gdrive" \| "folder"` |
| `sync.auto` | `bool` | `True` | Automatischer Sync |
| `sync.interval` | `int` | `5` | Minuten zwischen automatischen Syncs |
| `sync.nextcloud_server` | `str` | `""` | Server (z. B. `https://cloud.example.org`) |
| `sync.nextcloud_user` | `str` | `""` | Benutzername |
| `sync.nextcloud_folder` | `str` | `"WellNotes"` | Ordner auf dem Server |
| `sync.gdrive_auth` | `str` | `"goa"` | `"goa" \| "oauth"` |
| `sync.gdrive_client_id` | `str` | `""` | OAuth Client-ID |
| `sync.gdrive_folder` | `str` | `"WellNotes"` | Ordner in Google Drive |
| `sync.folder_path` | `str` | `""` | Lokaler Sync-Ordner |

Passwörter/Tokens liegen im Schlüsselbund (libsecret), nicht in `settings.json`.

## 8. Testen der Sync-Engine

`sync.run_sync` ist ohne GUI testbar:

```python
from wellnotes import sync
backend = sync.FolderBackend("/tmp/sync-remote")
result = sync.run_sync("/tmp/sync-local", backend, frozenset(), "test-key")
print(result.summary())
```

Für WebDAV kann ein lokaler Test-Server verwendet werden. Die Android-App hat einen portierten WebDAV-Backend in `mobile/lib/sync.dart`.

## 9. Änderungen am Sync

Wenn Sie ein neues Backend hinzufügen:

1. **Neue Klasse** mit `name`, `list()`, `download()`, `upload()`, `delete()` implementieren (siehe `FolderBackend` als Vorlage).
2. **In `make_backend()`** den neuen Provider-Zweig ergänzen.
3. **In `backend_key()`** eine Kennung für den neuen Provider zurückgeben.
4. **In `prefs.py`** den Provider in `PROVIDERS` eintragen und die UI-Gruppe für die Konfiguration hinzufügen.
5. **In `settings.DEFAULTS`** die neuen Schlüssel mit Standardwerten ergänzen.
