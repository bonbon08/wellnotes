# Benutzerhandbuch

## Inhalt
1. [Bibliothek](#bibliothek)
2. [Notizbuch und Werkzeuge](#notizbuch-und-werkzeuge)
   - [Werkzeuge in der Seitenleiste](#werkzeuge-in-der-seitenleiste)
   - [Mehrere Hefte: Tabs und geteilte Ansicht](#mehrere-hefte-tabs-und-geteilte-ansicht)
3. [Stift, Touch und Handflächenerkennung](#stift-touch-und-handflächenerkennung)
4. [Seiten](#seiten)
5. [Importieren](#importieren)
6. [Weitere Funktionen](#weitere-funktionen)
   - [Whiteboards](#whiteboards)
   - [Videos, Sprachnotizen und PowerPoint](#videos-sprachnotizen-und-powerpoint)
   - [Markdown-Notizen (MD)](#markdown-notizen-md)
   - [Lernkarten](#lernkarten)
   - [Eigene Schrift erstellen](#eigene-schrift-erstellen)
   - [Zusammen bearbeiten per Web-Link](#zusammen-bearbeiten-per-web-link)
7. [Exportieren](#exportieren)
8. [Synchronisation einrichten](#synchronisation-einrichten)
9. [Tastenkürzel](#tastenkürzel)
10. [Wo liegen meine Daten?](#wo-liegen-meine-daten)
11. [Problemlösung](#problemlösung)

---

## Bibliothek

Nach dem Start zeigt WellNotes die Bibliothek mit allen Notizbüchern und Ordnern.

- **Neu (+)**
  - *Notizbuch*: Titel, Format (A4, A4 quer, US Letter, A5), Umschlagfarbe, Papier und Papierfarbe wählen
  - *Ordner*
  - *Importieren…*
  - *Obsidian-Vault / Markdown-Ordner…*
- **Öffnen**: Klick auf ein Notizbuch oder einen Ordner. Der Pfeil oben links führt zurück zum übergeordneten Ordner.
- **Kontextmenü** (Rechtsklick oder langes Drücken): Umbenennen, Duplizieren, Als PDF exportieren, Verschieben, Löschen. Gelöschtes landet im Papierkorb.
- **Suche** (Lupe oder Strg+F): filtert den aktuellen Ordner nach Namen
- **Sortieren** (Menü): nach Datum oder Name
- **Drag & Drop**: Ziehe PDFs, Markdown-Dateien, Bilder, `.goodnotes`-Dateien, ZIP-Exporte oder ganze Ordner in das Fenster.
- **Sync-Knopf** (erscheint, wenn eine Synchronisation eingerichtet ist): startet sofort einen Abgleich

## Notizbuch und Werkzeuge

Die Werkzeugleiste unter der Titelleiste enthält die Werkzeuge. Rechts daneben stehen die Optionen des gewählten Werkzeugs. Wer die Werkzeuge lieber links in einer Spalte hat, schaltet die [Seitenleiste](#werkzeuge-in-der-seitenleiste) ein.

| Werkzeug | Taste | Bedienung | Optionen |
|---|---|---|---|
| Stift | P | Schreiben | *Füller* (Stärke folgt dem Druck) oder *Kuli* (gleichmäßig); 5 Farben + eigene Farbe; Stärke (siehe unten) |
| Textmarker | H | Markieren | 5 Farben, Stärke. Die Markierung liegt immer *unter* der Tinte. |
| Radierer | E | Über Striche fahren | *Ganzer Strich* löscht berührte Striche, *Präzise* radiert nur den berührten Teil; Größe |
| Formen | S | Form freihand zeichnen und loslassen | Wird zu Linie, Dreieck, Rechteck, Polygon, Ellipse oder Kreis. Nicht erkannte Formen bleiben freihand. |
| Lasso | L | Elemente umkreisen | Auswahl verschieben (ziehen), an den Ecken skalieren; Menü: Ausschneiden, Kopieren, Duplizieren, Löschen, Farbe ändern |
| Text | T | Auf die Seite klicken | Neues Textfeld oder vorhandenes bearbeiten; Esc oder Klick daneben beendet die Eingabe; Größe, Farben; *Auf Linien* (siehe unten) |
| Bild | – | Datei wählen | Wird mittig eingefügt und ist sofort ausgewählt. Bilder lassen sich auch mit Strg+V aus der Zwischenablage einfügen. |

**Eigene Farbe.** Der graue Farbpunkt ist frei belegbar: einmal klicken öffnet die Farbauswahl, Rechtsklick ändert die Farbe später.

**Stärke und Größe.** Jedes Werkzeug hat drei Vorgaben (die Punkte) und daneben einen Knopf mit der genauen Zahl.
- Der Knopf öffnet einen Regler und ein Eingabefeld für beliebige Werte. Die Spanne reicht beim Stift von 0,3 bis 30, beim Text von 8 bis 140.
- Was du dort einstellst, wird zur aktuell gewählten Vorgabe und bleibt gespeichert. So kannst du dir die drei Punkte selbst belegen.

**Text auf den Linien.** Mit *Auf Linien* (Optionen des Text-Werkzeugs, standardmäßig an) landet getippter Text auf liniertem, kariertem oder gepunktetem Papier genau auf den Linien.
- Die Schriftgröße passt sich dem Linienabstand an. Größere Schrift belegt ganze Vielfache der Linien: bis etwa Größe 40 eine Linie, die Vorgabe *Groß* (56) zwei Linien – passend für Überschriften –, noch größere Schrift drei und mehr.
- Jede Textzeile steht auf einer Linie (bzw. auf jeder zweiten, dritten …), auch beim automatischen Umbruch.
- Auf liniertem Papier beginnt der Text rechts vom roten Rand.

Ist *Auf Linien* aus, oder bei Blanko- und PDF-Seiten, gilt die eingestellte Textgröße.

**Zoom.** Strg+Mausrad, Pinch-Geste am Touchpad oder Touchscreen, Strg+Plus/Minus. Strg+0 passt wieder an die Breite an (Knopf in der Titelleiste).

**Vollbild.** F11 oder der Knopf mit den Pfeilen in der Titelleiste. Die Titelleiste verschwindet, und die Werkzeugleiste zeigt links *Vollbild verlassen* und Rückgängig/Wiederholen, rechts die Seitenzahl und *Neue Seite*. Mit F11 geht es zurück.

**Zurück zur Bibliothek.** Nur über den Pfeil oben links oder Alt+←. Das Heft bleibt dabei als Tab geöffnet (siehe unten). Wischgesten und die Esc-Taste führen absichtlich *nicht* zurück, damit nichts versehentlich zugeht.

**Rückgängig/Wiederholen.** Strg+Z / Strg+Umschalt+Z oder die Pfeile in der Titelleiste. Das gilt auch für Radieren, Verschieben und Seitenänderungen.

**Speichern.** Passiert automatisch 1,5 Sekunden nach jeder Änderung und beim Schließen. Strg+S speichert sofort.

### Werkzeuge in der Seitenleiste

Statt der Leiste oben können die Werkzeuge in einer Spalte links stehen – mehr Platz für die Seite, gut erreichbar mit dem Stift. Einschalten: Menü ☰ → *Werkzeuge in der Seitenleiste*, der Knopf ganz rechts in der Werkzeugleiste oder Einstellungen → Bedienung. Die Wahl gilt für alle Hefte und bleibt gespeichert.

Die Spalte enthält von oben nach unten:
- **Haus** (zurück zur Bibliothek) und **Exportieren/Teilen** (PDF, `.goodnotes`, `.wellnotes`, Web-Link)
- **Stift, Radierer, Textmarker** · **Text, Bild, Lasso** · **Formen, Formel, Mikrofon** (Sprachnotiz)
- die **Einstellungen des gewählten Werkzeugs** (Farben, Stärke, Füller/Kuli, *Auf Linien* …)
- Rückgängig, Wiederholen, an Breite anpassen
- unten: **geteilte Ansicht**, **MD** (zwischen Markdown-Notizen und Zeichnen wechseln) und **nach oben schieben** (zurück zur Leiste oben)

Die Titelleiste entfällt. Oben links steht der Titel mit der Seitenzahl (daran lässt sich das Fenster verschieben), oben rechts Seitenübersicht, neue Seite, Menü und die Fensterknöpfe.

### Mehrere Hefte: Tabs und geteilte Ansicht

**Tabs.** Jedes Heft, das du in der Bibliothek öffnest, kommt als eigener Tab dazu. Die Tableiste erscheint, sobald zwei oder mehr Hefte offen sind. Ein Tipp auf einen Tab wechselt das Heft, das ✕ schließt es (vorher wird gespeichert).
- Der Pfeil oben links führt zur Bibliothek, *ohne* die Hefte zu schließen. Oben rechts zeigt die Bibliothek dann „*n* offen“; damit geht es zurück zu den Heften.
- Der „+“-Knopf rechts in der Tableiste (Strg+T) öffnet die Bibliothek, um ein weiteres Heft dazuzunehmen.
- Ein schon geöffnetes Heft wird nicht doppelt geöffnet, sondern sein Tab ausgewählt.
- Tabs lassen sich mit der Maus oder dem Finger umsortieren.

**Geteilte Ansicht.** Der Knopf mit den zwei Spalten in der Titelleiste (oder Menü ☰ → *Geteilte Ansicht*, Strg+\\) teilt das Fenster in zwei Hälften, z. B. für ein Skript links und die Mitschrift rechts.
- Sind mehrere Hefte offen, wandert das aktuelle Heft nach rechts. Ist nur eins offen, bietet die rechte Hälfte *Heft öffnen…* an.
- Jede Hälfte hat eigene Tabs, eine eigene Titelleiste (Rückgängig, Seiten, Menü) und eine eigene Werkzeugleiste. Stift, Farben und Größen gelten für beide.
- Die Hälfte, in der du zuletzt geschrieben oder getippt hast, ist mit einer farbigen Linie markiert. Neue Hefte aus der Bibliothek landen dort bzw. in der Hälfte, deren „+“ du gedrückt hast.
- Tabs lassen sich zwischen den Hälften hin- und herziehen. Die Trennlinie in der Mitte verschiebt die Aufteilung.
- Wird die Werkzeugleiste zu schmal, lässt sie sich seitlich wischen bzw. scrollen.
- Nochmal auf den Knopf: Alle Hefte kommen wieder in eine Tableiste. Schließt du das letzte Heft einer Hälfte, endet die geteilte Ansicht von selbst.

![Geteilte Ansicht mit Tabs](screenshots/split-view.png)

**Umbenennen, Verschieben, Löschen** eines geöffneten Hefts in der Bibliothek schließt vorher seinen Tab (mit Speichern).

## Stift, Touch und Handflächenerkennung

WellNotes nutzt die Tablet-Unterstützung von GTK 4 und funktioniert damit unter Wayland und X11 mit Wacom, Huion, XP-Pen, Surface-Pen und anderen Stift-Displays.

- **Druck** steuert die Strichstärke des Füllers.
- **Radierer-Spitze** (Stift umdrehen) und **Stifttaste gedrückt halten** radieren, egal welches Werkzeug gewählt ist.
- **Finger** scrollen und zoomen standardmäßig. So zeichnet die aufliegende Hand nicht mit.
- **Mit dem Finger zeichnen** (Menü ☰ im Notizbuch) schaltet Fingerzeichnen ein. Sobald ein Stift benutzt wurde, scrollen Finger wieder, damit die Handflächenerkennung greift.
- Mit **zwei Fingern** zoomen und gleichzeitig verschieben; der Inhalt bleibt dabei unter den Fingern.
- Nach einem schnellen **Wisch mit dem Finger** gleitet die Seite noch etwas weiter, wie in Tablet-Apps üblich.
- Die **mittlere Maustaste** verschiebt die Ansicht.

**Leistung auf älteren Geräten.** Damit Schreiben auch auf schwachen Tablets flüssig bleibt:
- Seiten liegen als Texturen auf der Grafikkarte.
- Ein neuer Strich wird während des Schreibens nur stückweise ergänzt.
- Seiten werden im Hintergrund gezeichnet.

## Seiten

- **Neue Seite**: „+“ in der Titelleiste oder Strg+Umschalt+N. Sie bekommt dieselbe Vorlage wie die aktuelle Seite.
- **Seitenübersicht**: Raster-Knopf oben links. Klick springt zur Seite; Rechtsklick: davor/danach einfügen, duplizieren, nach oben/unten, löschen.
- **Papiervorlage ändern** (Menü ☰): für die aktuelle Seite oder alle Seiten. PDF-Seiten behalten ihren Hintergrund.
- **PDF, Markdown oder Bild einfügen** (Menü ☰): Die neuen Seiten kommen hinter die aktuelle Seite.

## Importieren

| Quelle | So geht’s | Ergebnis |
|---|---|---|
| PDF | Importieren… oder Drag & Drop | Ein Notizbuch, jede PDF-Seite wird beschreibbarer Hintergrund |
| Markdown (`.md`) | Importieren… oder Drag & Drop | Wird typografisch gesetzt und ist dann beschreibbar wie ein PDF |
| Bild | Importieren… oder Drag & Drop | Notizbuch mit dem Bild auf der ersten Seite |
| `.goodnotes` | Importieren… oder Drag & Drop | Wird in die Bibliothek kopiert |
| Obsidian-Vault, Logseq-, Joplin- oder sonstiger Markdown-Ordner | + → *Obsidian-Vault / Markdown-Ordner…* oder Ordner ins Fenster ziehen | Neuer Bibliotheksordner mit gleicher Struktur, jede Notiz und jedes PDF wird ein Notizbuch |
| Notion | Notion → Export → *Markdown & CSV*, ZIP importieren | Wie ein Markdown-Ordner; Notion-IDs werden aus den Namen entfernt |

Große Importe laufen im Hintergrund. Ein Balken oben zeigt den Fortschritt, dort lässt sich der Import auch abbrechen. Die Quelldateien werden nur gelesen, nie verändert.

### Unterstützte Markdown- und Obsidian-Syntax

- **Grundlagen**:
  - Überschriften
  - **fett**, *kursiv*, ~~durchgestrichen~~, `Code`
  - Links
  - verschachtelte Listen, Aufgabenlisten
  - Zitate, Codeblöcke, Tabellen, Trennlinien
  - Bilder (auch mehrere hintereinander, neben Text und in Tabellenzellen; lokale Dateien, Web-Adressen und eingebettete `data:`-Bilder)
- **Obsidian**:
  - `[[Notiz]]`, `[[Notiz|Alias]]`, `[[Notiz#Überschrift]]` werden als Links dargestellt.
  - `![[bild.png]]`, `![[bild.png|300]]`: Das Bild wird irgendwo im Vault gesucht und optional skaliert.
  - `![[Andere Notiz]]`, `![[Andere Notiz#Abschnitt]]`: Inhalt bzw. Abschnitt wird eingebettet.
  - `![[skript.pdf]]`: Die Seiten des PDFs werden an die Notiz angehängt.
  - Callouts `> [!note]`, `> [!warning] Titel` … in passenden Farben
  - `==Markierung==`, `#tags`, Fußnoten `[^1]`
  - `%%Kommentare%%` werden ausgeblendet, ebenso die Properties (YAML-Kopf).
- **LaTeX-Formeln**:
  - `$…$` im Text, `$$…$$` als abgesetzte Formel, auch in Tabellen und Callouts
  - Unterstützt werden Brüche, Wurzeln, Indizes, Integrale, Summen, griechische Buchstaben, `\vec`, `\overline`, `\mathbb`, `\text` …
  - Dazu die Umgebungen `pmatrix`, `bmatrix`, `vmatrix`, `matrix`, `cases` und `aligned`/`align`/`gather`.
  - Voraussetzung ist Matplotlib (`python-matplotlib`). Fehlt es, oder ist eine Formel nicht darstellbar, erscheint der Quelltext kursiv.

## Formeln auf die Seite setzen

- **∑-Knopf** in der Werkzeugleiste, Menü ☰ → *Formel einfügen…* oder **Strg+M**.
- Im Dialog die Formel in LaTeX eingeben, die Vorschau zeigt das Ergebnis. Die Schaltflächen fügen häufige Bausteine ein (Bruch, Wurzel, Summe, Integral, Vektor …).
- Die Formel wird als Bild in die Mitte der sichtbaren Seite gesetzt. Sie lässt sich verschieben und skalieren wie ein Bild.
- Zum Ändern die Formel auswählen; im Auswahl-Menü erscheint **∑ bearbeiten**.
- Voraussetzung ist Matplotlib (`python-matplotlib`).

## Weitere Funktionen

### Whiteboards

Beim Anlegen eines Notizbuchs *Whiteboard* einschalten. Statt Seiten gibt es eine große Fläche (Querformat). Wer nahe am rechten oder unteren Rand zeichnet, schreibt oder etwas einfügt, bekommt dort automatisch mehr Platz. Papier (blanko, kariert, gepunktet …) und alle Werkzeuge funktionieren wie gewohnt.

### Videos, Sprachnotizen und PowerPoint

- **Video einfügen:** Menü ☰ → *Video einfügen…* (mp4, webm, mkv, mov …). Auf der Seite erscheint ein Vorschaubild mit Name und Länge (mit `ffmpeg` ein Bild aus dem Video).
- **Sprachnotiz:** Menü ☰ → *Sprachnotiz aufnehmen* oder das Mikrofon in der Seitenleiste. Ein roter Balken zeigt die laufende Aufnahme; *Beenden und einfügen* (oder nochmal aufs Mikrofon) setzt sie auf die Seite.
- **Abspielen:** Video oder Sprachnotiz mit dem Lasso antippen → *▶ Abspielen*.
- Videos und Sprachnotizen lassen sich wie Bilder verschieben und skalieren. GoodNotes, die Android-App und der PDF-Export zeigen nur das Vorschaubild. Große Videos machen das Heft entsprechend groß.
- **PowerPoint und Office:** Menü ☰ → *PowerPoint / Office einfügen…* oder einfach in der Bibliothek importieren (.pptx, .ppt, .odp, .key, .docx, .odt, .xlsx …). LibreOffice wandelt die Datei in PDF-Seiten um, auf die du schreiben kannst. Dafür muss LibreOffice installiert sein (`sudo pacman -S libreoffice-fresh`).

### Markdown-Notizen (MD)

Jedes Heft hat zusätzlich Notizen in Markdown: Menü ☰ → *Markdown-Notizen*, Strg+Umschalt+M oder *MD* in der Seitenleiste. Dasselbe wechselt zurück zum Zeichnen.
- *Aus Heft* fügt den getippten und (mit OCR) erkannten Text aller Seiten an.
- *Als Seiten* setzt die Notizen wie einen Markdown-Import (mit Formeln) und hängt sie als neue Seiten an.
- Die Notizen werden mit dem Heft gespeichert und landen im `.wellnotes`-Paket unter `Notizen/`.

### Lernkarten

Menü ☰ → *Lernkarten…*
- **Neue Karte** (+): Vorderseite (Frage) und Rückseite (Antwort) eintippen.
- **Aus der Seite:** Etwas mit dem Lasso auswählen → *Lernkarte* im Auswahlmenü. Die Auswahl wird als Bild zur Vorderseite.
- **Mit KI:** *Mit KI…* erstellt 10 bis 30 Karten aus dem Heft (Anbieter wie beim Lernzettel, siehe unten).
- **Lernen:** zeigt die fälligen Karten in zufälliger Reihenfolge. *Gewusst* schiebt eine Karte ein Fach weiter (wieder fällig nach 1, 3, 7, 21 Tagen), *Nochmal* zurück in Fach 1 – sie kommt in derselben Runde noch einmal.

### Eigene Schrift erstellen

Menü ☰ → *Eigene Schrift erstellen…* (oder Einstellungen → Schrift).
- Ein Zeichen auswählen und im Feld rechts mit Stift, Finger oder Maus zeichnen. Hilfslinien zeigen Großbuchstabenhöhe, x-Höhe, Grundlinie und Unterlänge; der blasse Buchstabe dient als Vorlage.
- Pfeile wechseln zum vorigen/nächsten Zeichen, ↶ entfernt den letzten Strich. Gezeichnete Zeichen sind grün markiert, die Vorschau zeigt „Hallo Welt 123“.
- *Installieren & benutzen* erstellt eine TrueType-Schrift, installiert sie (für WellNotes und alle anderen Programme) und stellt sie als Schrift für neue Textfelder ein. Fehlende Zeichen nimmt der Computer aus einer normalen Schrift.
- *Als TTF exportieren…* speichert die Schrift als Datei, z. B. für Word oder andere Rechner.
- Deine Zeichnungen bleiben gespeichert (`~/.local/share/wellnotes/handschrift/`), du kannst später weiterzeichnen.

### Zusammen bearbeiten per Web-Link

Menü ☰ → *Zusammen bearbeiten (Web-Link)…* → *Heft freigeben*.
- Den Link kopieren und weitergeben. Im Browser (Handy, Tablet, Laptop) erscheinen alle Seiten; dort gibt es Stift (mit Druck), Textmarker, Radierer, Text und Farben. *Finger* schaltet um zwischen Scrollen und Zeichnen mit dem Finger.
- Was andere schreiben, erscheint sofort in WellNotes (und lässt sich mit Strg+Z rückgängig machen). Was du in WellNotes schreibst, sehen die anderen nach einem Moment.
- **Lokal über den PC:** Der Link nutzt die Adresse deines Rechners im Heimnetz, z. B. `http://192.168.1.20:8765/…`. Alle müssen im selben (W)LAN sein, eventuell muss die Firewall den Port erlauben.
- **Über einen Server:** Unter *Öffentliche Adresse* trägst du eine Adresse ein, die aus dem Internet auf den Port deines Rechners weiterleitet (z. B. ein eigener Server mit Reverse Proxy oder ein Tunnel). Der Link beginnt dann mit dieser Adresse.
- Der Link enthält einen zufälligen Schlüssel; ohne ihn gibt es keinen Zugriff. Die Freigabe endet beim Ausschalten oder wenn du das Heft schließt. Wer den Link hat, kann das Heft lesen und ändern – gib ihn nur an Leute, denen du das erlaubst.

## Lernzettel mit KI erstellen

Aus einem Notizbuch wird ein Lernzettel (Überschriften, Stichpunkte, LaTeX-Formeln) als neues Notizbuch.

- Bibliothek: Rechtsklick auf das Heft → *Lernzettel mit KI erstellen…* · Im Heft: Menü ☰ → *Lernzettel mit KI erstellen…*
- **Anbieter wählen:**
  - **Anthropic (Claude):** API-Schlüssel nötig (Umgebungsvariable `ANTHROPIC_API_KEY` oder Eingabe im Dialog).
  - **OpenAI-kompatibel:** Server-Adresse, Modell und Schlüssel. Passt zu OpenAI (`https://api.openai.com/v1`), Mistral, LM Studio, llama.cpp-Server und anderen Diensten mit `/chat/completions`. Umgebungsvariable `OPENAI_API_KEY` wird ebenfalls gelesen.
  - **Ollama (lokal):** Kein Schlüssel. Server unter `http://localhost:11434/v1` (Standard), z. B. mit `ollama pull llama3.2-vision`. Handschrift braucht ein Modell, das Bilder versteht.
- Schlüssel werden im Schlüsselbund gespeichert, Server und Modell in den Einstellungen.
- **Was gesendet wird:** Text aus PDFs und Textfeldern, dazu handgeschriebene Seiten als Bild (abschaltbar). Höchstens 60 Seiten. Bei Anthropic und OpenAI gehen die Inhalte an deren Server; bei Ollama bleiben sie auf deinem Rechner.
- Die Erstellung läuft im Hintergrund und kann einige Minuten dauern. Das Ergebnis öffnet sich danach als „Lernzettel – Name“.

Auch eine einzelne `.md`-Datei aus einem Vault findet ihre Bilder und Einbettungen, denn WellNotes erkennt den Vault am Ordner `.obsidian`.

## Exportieren

- **Als PDF** (Menü ☰ im Notizbuch, Strg+E oder Kontextmenü in der Bibliothek): Vektor-PDF in Originalgröße, Handschrift bleibt scharf.
- **Als `.goodnotes`**: Kopie im GoodNotes-Format.
- **Als `.wellnotes`**: ein Paket mit allem, was zum Heft gehört (ZIP-Datei, lässt sich in der Bibliothek wieder importieren):

  | Inhalt | Zweck |
  |---|---|
  | `files.json` | Was im Paket steckt (Titel, Seitenzahl, Liste aller Dateien) |
  | `Titel.goodnotes` | Das Heft selbst, verlustfrei |
  | `Titel.pdf` | Alle Seiten als PDF |
  | `Titel.md` | Reine Textansicht: getippter und erkannter Text, Formeln, Bilder und Handschrift als ASCII-Bild |
  | `Notizen/` | Markdown-Notizen und Lernkarten (`lernkarten.json`, `lernkarten.md`) |
  | `P-ascii/` | Jedes Bild und jede handgeschriebene Seite als ASCII-Bild |
  | `voice/`, `video/` | Sprachnotizen und Videos als Dateien |

Notizbücher liegen ohnehin als `.goodnotes`-Datei im Bibliotheksordner. Die Kopie ist nur nötig, wenn sie woanders landen soll.

## Synchronisation einrichten

Menü ☰ → **Einstellungen** (Strg+Komma) → **Synchronisation**.

![Sync-Einstellungen](screenshots/sync-settings.png)

Synchronisiert werden alle Notizbücher und Ordner der Bibliothek, in beide Richtungen:
- beim Start
- nach dem Schließen eines Notizbuchs
- im eingestellten Intervall
- jederzeit über den Sync-Knopf in der Bibliothek

**Verbindung testen** prüft die Einstellungen, ohne etwas zu verändern.

### Nextcloud (oder anderer WebDAV-Server)

1. In Nextcloud: Avatar → *Persönliche Einstellungen* → *Sicherheit* → *Neues App-Passwort erstellen*.
2. In WellNotes:
   - **Dienst**: *Nextcloud / WebDAV*
   - **Server**: z. B. `https://cloud.example.org`
   - **Benutzername**
   - **App-Passwort**: eintragen und mit ✓ bestätigen
3. **Ordner in der Nextcloud**: Vorgabe ist `WellNotes`. Unterordner wie `Notizen/WellNotes` sind möglich, fehlende Ordner werden angelegt.
4. **Unsichere Verbindung erlauben** (nur bei Bedarf): Ist das Zertifikat des Servers abgelaufen oder selbstsigniert, bricht die Verbindung mit einem SSL-Fehler ab. Mit diesem Schalter wird der Fehler ignoriert. Dann ist die Verbindung nicht gegen Mitlesen oder Manipulation geschützt. Besser ist es, das Zertifikat am Server zu erneuern.

Für andere WebDAV-Server die vollständige WebDAV-URL als Server eintragen, z. B. `https://dav.example.org/remote.php/webdav`.

### Google Drive

**Variante A: GNOME Online-Konten** (am einfachsten unter GNOME)
1. GNOME-Einstellungen → *Online-Konten* → *Google*. Anmelden und **Dateien** aktivieren.
2. In WellNotes: **Dienst** *Google Drive*, **Anmeldung** *GNOME Online-Konten*. Das Konto wird angezeigt.

**Variante B: Eigene OAuth-Client-ID** (jede Desktop-Umgebung)

Google verlangt für Drive-Zugriffe eine registrierte App. Die Einrichtung dauert einmalig etwa fünf Minuten:
1. [Google Cloud Console](https://console.cloud.google.com/) → neues Projekt anlegen.
2. *APIs und Dienste* → *Bibliothek* → **Google Drive API** aktivieren.
3. *OAuth-Zustimmungsbildschirm*: Typ „Extern“, und dich selbst als Testnutzer eintragen.
4. *Anmeldedaten* → *Anmeldedaten erstellen* → *OAuth-Client-ID* → Typ **Desktop-App**.
5. In WellNotes: **Anmeldung** *Eigene OAuth-Client-ID*, **Client-ID** und **Client-Secret** eintragen, dann **Im Browser anmelden**.

WellNotes fordert nur den Bereich `drive.file` an, sieht also ausschließlich die Dateien, die es selbst angelegt hat. Sie liegen im Ordner `WellNotes` in deinem Drive.

### Ordner

Synchronisiert mit einem beliebigen Ordner, zum Beispiel:
- `~/Nextcloud/WellNotes`, wenn der Nextcloud-Desktop-Client schon läuft
- dem Ordner des Google-Drive- oder Dropbox-Clients
- einem USB-Stick

Der Sync-Ordner darf nicht innerhalb der Bibliothek liegen (und umgekehrt).

**Alternative ohne Sync-Funktion:** Unter *Allgemein → Speicherort* die Bibliothek direkt in einen Ordner legen, den ein Sync-Client abgleicht.

### So verhält sich der Abgleich

| Situation | Ergebnis |
|---|---|
| Nur lokal geändert | wird hochgeladen |
| Nur in der Cloud geändert | wird heruntergeladen |
| Auf beiden Seiten geändert | lokale Version bleibt, die andere wird als „Name (Konflikt Datum).goodnotes“ auf beiden Seiten gespeichert |
| Auf einer Seite gelöscht, auf der anderen unverändert | wird auch dort gelöscht (lokal in den Papierkorb) |
| Notizbuch ist gerade geöffnet | wird nicht von außen überschrieben, sondern nach dem Schließen abgeglichen |
| Erster Abgleich, Datei existiert auf beiden Seiten | identische Dateien werden erkannt, sonst entsteht eine Konfliktkopie |

Passwörter und Tokens liegen im System-Schlüsselbund (libsecret, z. B. GNOME Keyring oder KWallet). Ohne Schlüsselbund landen sie in `~/.config/wellnotes/secrets.json`, nur für dich lesbar.

## Tastenkürzel

| Kürzel | Aktion |
|---|---|
| P / H / E / S / L / T | Stift / Textmarker / Radierer / Formen / Lasso / Text |
| Strg+Z, Strg+Umschalt+Z, Strg+Y | Rückgängig, Wiederholen |
| Strg+X / C / V / D | Ausschneiden, Kopieren, Einfügen, Duplizieren |
| Entf, Rücktaste | Auswahl löschen |
| Strg+Umschalt+N | Neue Seite |
| Strg+M | Formel einfügen |
| Strg+Umschalt+M | Zwischen Markdown-Notizen und Zeichnen wechseln |
| Bild auf / Bild ab | Vorherige / nächste Seite |
| Strg+Plus / Strg+Minus / Strg+0 | Zoom / an Breite anpassen |
| Strg+S | Sofort speichern |
| F11 | Vollbild ein/aus |
| Alt+← | Zur Bibliothek (Hefte bleiben offen) |
| Strg+T | Weiteres Heft öffnen (Bibliothek) |
| Strg+W | Heft (Tab) schließen |
| Strg+Tab, Strg+Umschalt+Tab | Nächster / vorheriger Tab |
| Strg+\\ | Geteilte Ansicht ein/aus |
| Strg+E | Als PDF exportieren |
| Strg+N / Strg+O / Strg+F | Neues Notizbuch / Importieren / Suchen (Bibliothek) |
| Strg+Komma | Einstellungen |
| Strg+Q | Beenden |

## Wo liegen meine Daten?

| Was | Wo |
|---|---|
| Notizbücher | `~/Dokumente/WellNotes` (änderbar in den Einstellungen oder mit `WELLNOTES_LIBRARY=/pfad`) |
| Einstellungen | `~/.config/wellnotes/settings.json` |
| Passwörter/Tokens | System-Schlüsselbund |
| Sync-Zustand | `.wellnotes-sync.json` im Bibliotheksordner |

Jedes Notizbuch ist eine einzelne `.goodnotes`-Datei. Ordner in der Bibliothek sind normale Ordner. Du kannst sie also auch mit dem Dateimanager verwalten, die Bibliothek aktualisiert sich automatisch.

## Problemlösung

- **Der Stift reagiert nicht oder der Druck wirkt nicht.** Prüfe in den Systemeinstellungen (Wacom/Grafiktablett), ob das Gerät erkannt wird. Unter X11 wird der Treiber `xf86-input-wacom` oder `libinput` benötigt. Ohne Druckdaten zeichnet der Füller mit mittlerer Stärke.
- **Finger zeichnen nicht.** Das ist Absicht (Handflächenerkennung). Schalte im Menü ☰ *Mit dem Finger zeichnen* ein.
- **Nextcloud: „Anmeldung abgelehnt“.** Verwende ein App-Passwort, nicht das normale Passwort, vor allem bei aktivierter Zwei-Faktor-Anmeldung.
- **Google Drive: „Kein Google-Konto … gefunden“.** Prüfe, ob in den GNOME Online-Konten der Schalter *Dateien* aktiv ist, oder nutze eine eigene Client-ID.
- **Eine `.goodnotes`-Datei sieht anders aus als in GoodNotes.** Bitte ein [Issue](https://github.com/bonbon08/wellnotes/issues) eröffnen, möglichst mit einer Beispieldatei ohne private Inhalte.
- **Fehlerausgaben ansehen.** WellNotes im Terminal starten (`wellnotes`); Meldungen erscheinen dort.
