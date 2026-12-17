# KI-Zugriff per MCP

WellNotes bringt einen kleinen **MCP-Server** mit (`wellnotes-mcp`). Damit können KI-Assistenten wie Claude Desktop oder Claude Code deine Hefte **lesen und durchsuchen**: Bibliothek auflisten, den getippten Text eines Hefts holen und über alle Hefte suchen.

Lesen ist immer erlaubt. **Schreiben** ist aus. Es lässt sich unter Einstellungen → KI-Zugriff (MCP) erlauben, oder beim Start mit `--allow-write`. Dann darf die KI Textfelder zu bestehenden Seiten und leere Seiten hinzufügen. Dabei gilt:

- Nur Hefte, die **nicht** gerade in WellNotes geöffnet sind. Die App hält offene Hefte im Speicher und speichert sie automatisch. Würde die KI sie von außen ändern, gingen Änderungen stillschweigend verloren. Der Server prüft das über die Liste der offenen Hefte, die jede laufende App schreibt.
- Nur Textfelder und leere Seiten. Striche werden nie angelegt oder geändert. Die GoodNotes-Daten bleiben unverändert; WellNotes schreibt sie beim nächsten Speichern neu.

## Was die KI sieht

| Werkzeug | Zweck |
|---|---|
| `list_notebooks(folder?)` | Alle Hefte (relativer Pfad, Titel, Seitenzahl, Änderungsdatum), optional nur in einem Unterordner |
| `get_notebook(path, pages?)` | Titel und pro Seite der **getippte Text** aus den Textfeldern, Papier, Anzahl Striche und Bilder |
| `search_notebooks(query, folder?, limit?)` | Volltextsuche (Groß-/Kleinschreibung egal) mit Seitenzahl und Ausschnitt |
| `get_note(name)` | Ein Heft per **Name** (Titel, Dateiname oder Pfad): Text aller Seiten und pro Seite der Pfad eines **PNG-Bildes**, auf dem die KI auch Handschrift lesen kann |
| `get_note_page(name, page)` | Wie `get_note`, nur für eine Seite |
| `add_text_box(path, page, text, x?, y?, width?, size?)` | Nur mit erlaubtem Schreiben: Textfeld zu einer bestehenden Seite hinzufügen |
| `add_note(name)` | Nur mit erlaubtem Schreiben: eine leere Seite am Ende anhängen (Größe und Papier wie die letzte Seite) |

Grenzen:
- **Handschrift als Text gibt es nur mit OCR.** Ohne OCR sieht die KI in `get_notebook` nur, dass auf einer Seite Striche sind. `get_note`/`get_note_page` liefern aber ein Bild jeder Seite; eine KI, die Bilder lesen kann, erkennt die Handschrift darauf. Die Bilder liegen unter `~/.cache/wellnotes/mcp-pages/`. Ohne PyGObject im Python des Servers rendert WellNotes sie über das System-`python3`. Mit OCR (Einstellungen → Handschrift-Erkennung) steht das Erkannte im Feld `handwriting_text`. Die Erkennung läuft lokal mit `tesseract` und ist bei Handschrift eingeschränkt.
- Hefte, die GoodNotes nach dem letzten Speichern in WellNotes verändert hat, werden aus den GoodNotes-Daten gelesen. Dort fehlen die Textfelder (`"source": "goodnotes"` in der Antwort).
- Die KI sieht nur den Bibliotheksordner. Synchronisations-Zugangsdaten und andere Einstellungen werden nicht gelesen.

## Einrichtung

Am einfachsten führst du im Checkout aus:

```bash
./scripts/install-mcp.sh
```

Das Skript legt eine eigene venv unter `~/.local/share/wellnotes-mcp` an (mit Zugriff auf die Systempakete, damit die Seitenbilder gerendert werden können), installiert `mcp` dort, registriert den Server bei Claude Code und gibt den Block für Claude Desktop aus. Die Systempakete bleiben unberührt. Danach Claude Code neu starten.

Die manuellen Schritte stehen darunter.

Der Server braucht das Paket `mcp` (Python ≥ 3.10). GTK wird nicht benötigt.

Eine ältere, installierte Version von WellNotes (zum Beispiel aus dem Arch-Paket) enthält den Server nicht, und das Extra `[mcp]` gibt es dort nicht. Deshalb startest du den Server direkt aus dem Checkout und installierst nur das `mcp`-Paket:

```bash
pip install --user "mcp>=1.2,<2" --break-system-packages   # bzw. in einer venv ohne die Option
```

Den Pfad zum Checkout (hier `~/wellnotes`) setzt du in der Client-Konfiguration über `PYTHONPATH`. Dann wird der Code aus dem Checkout geladen und nicht die installierte Version.

### Claude Code

```bash
claude mcp add wellnotes -e PYTHONPATH=/home/bonbon/wellnotes -- python3 -m wellnotes.mcp_server
```

### Claude Desktop

In `claude_desktop_config.json` unter `mcpServers`:

```json
{
  "mcpServers": {
    "wellnotes": {
      "command": "python3",
      "args": ["-m", "wellnotes.mcp_server"],
      "env": {"PYTHONPATH": "/home/bonbon/wellnotes"}
    }
  }
}
```

Läuft der Server nicht im Bibliotheks-Standardort, gibst du ihn mit an, indem du `"args"` um `"--library", "/pfad/zur/bibliothek"` erweiterst.

Wenn du `pip install -e ".[mcp]"` im Checkout ausführst (am besten in einer venv), gibt es zusätzlich den Befehl `wellnotes-mcp`.

## Welcher Ordner wird gelesen?

In dieser Reihenfolge:
1. `--library` beziehungsweise die Umgebungsvariable `WELLNOTES_LIBRARY`
2. Der in den Einstellungen gesetzte Bibliotheksordner (`library` in `~/.config/wellnotes/settings.json`)
3. `Dokumente/WellNotes` im Benutzerverzeichnis

Der Server verlässt diesen Ordner nie, auch nicht über Symlinks oder `..`.

## Datenschutz

Alles, was im Bibliotheksordner liegt, kann die verbundene KI lesen. Der Server schickt nichts ins Netz. Ob der Text an einen KI-Anbieter geht, entscheidet der Client, den du nutzt.
