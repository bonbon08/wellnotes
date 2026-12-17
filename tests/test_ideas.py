"""Headless tests for the features from the ideas sketch:

    python3 tests/test_ideas.py
"""

import json
import math
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from wellnotes import ai, cards, fileformat, fontmaker, media, render, wellformat  # noqa: E402
from wellnotes.canvas import lines_for_size  # noqa: E402
from wellnotes.model import Document, Image, Page, Stroke, Text  # noqa: E402


class FontMakerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wn-font-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_builds_font_with_drawn_characters(self):
        from fontTools.ttLib import TTFont
        circle = [[300 + 150 * math.cos(t / 20 * 6.3), 560 + 150 * math.sin(t / 20 * 6.3)] for t in range(21)]
        project = {"name": "Jans Schrift", "width": 60, "glyphs": {"o": [circle], "l": [[[300, 150], [300, 800]]],
                                                                   "i": [[[300, 450], [300, 800]], [[300, 330]]]}}
        path = os.path.join(self.tmp, "x.ttf")
        self.assertEqual(fontmaker.build_font(project, path), "Jans Schrift")
        font = TTFont(path)
        cmap = font.getBestCmap()
        for ch in "oli ":
            self.assertIn(ord(ch), cmap)
        glyph = font["glyf"][cmap[ord("o")]]
        self.assertGreater(glyph.numberOfContours, 5)
        self.assertEqual(font["name"].getDebugName(1), "Jans Schrift")

    def test_outline_contours_all_clockwise(self):
        for c in fontmaker.outline([[[0, 0], [100, 50], [200, 0]], [[50, 50]]], 40):
            self.assertLess(fontmaker._area(c), 0)

    def test_project_roundtrip(self):
        os.environ["XDG_DATA_HOME"] = self.tmp
        try:
            fontmaker.save_project({"name": "Test", "width": 50, "glyphs": {"a": [[[1, 2], [3, 4]]]}})
            p = fontmaker.load_project("Test")
            self.assertEqual(p["glyphs"]["a"], [[[1, 2], [3, 4]]])
            self.assertEqual([x["name"] for x in fontmaker.list_projects()], ["Test"])
        finally:
            del os.environ["XDG_DATA_HOME"]


class TextLineTests(unittest.TestCase):
    def test_bigger_text_takes_whole_lines(self):
        self.assertEqual(lines_for_size(20), 1)
        self.assertEqual(lines_for_size(28), 1)
        self.assertEqual(lines_for_size(56), 2)
        self.assertEqual(lines_for_size(90), 3)


class CardTests(unittest.TestCase):
    def test_leitner_boxes(self):
        c = cards.new_card("F", "m·a")
        now = 1_000_000.0
        for box in (2, 3, 4, 5, 5):
            cards.answer(c, True, now)
            self.assertEqual(c["box"], box)
            self.assertFalse(cards.is_due(c, now + 60))
        cards.answer(c, False, now)
        self.assertEqual(c["box"], 1)
        self.assertTrue(cards.is_due(c, now))

    def test_ai_flashcards_parse_json(self):
        doc = Document("Physik")
        page = Page(1000, 1400)
        page.elements.append(Text("Die Kraft ist F = m a. Einheit Newton.", 10, 10, 500))
        doc.pages.append(page)
        answer = 'Hier: [{"front": "Formel für Kraft?", "back": "$F = m a$"}, {"front": "", "back": "x"}]'

        def post(url, headers, body):
            self.assertIn("Lernkarten", body["system"])
            return {"content": [{"type": "text", "text": answer}]}
        out = ai.flashcards(doc, ai.Config(provider="anthropic", images=False), "key", post=post)
        self.assertEqual(out, [{"front": "Formel für Kraft?", "back": "$F = m a$"}])

    def test_ai_flashcards_rejects_garbage(self):
        doc = Document("X")
        doc.pages.append(Page(100, 100, elements=[Text("Inhalt " * 20, 0, 0, 90)]))
        with self.assertRaises(ai.AIError):
            ai.flashcards(doc, ai.Config(images=False), "k",
                          post=lambda *a: {"content": [{"type": "text", "text": "keine Karten"}]})


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wn-bundle-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _doc(self):
        doc = fileformat.new_notebook("Bio Zelle")
        page = doc.pages[0]
        page.elements.append(Text("Mitochondrien = Kraftwerk", 60, 60, 600))
        page.elements.append(Stroke([(100, 300, .5), (400, 320, .5), (500, 500, .5)], width=6))
        png = render.elements_png([page.elements[1]], render.ResourceCache(doc))
        page.elements.append(fileformat.fit_image(doc.add_attachment(png), 200, 100, page, 500, 900))
        voice = Image(doc.add_attachment(png), 100, 1100, 300, 60, media=doc.add_attachment(b"OggS-fake"),
                      media_type="audio", name="Merksatz.ogg")
        page.elements.append(voice)
        doc.notes = "# Zelle\n\nZellkern, Membran."
        doc.cards = [cards.new_card("Kraftwerk der Zelle?", "Mitochondrien")]
        return doc

    def test_export_layout_and_import(self):
        doc = self._doc()
        out = os.path.join(self.tmp, "Bio.wellnotes")
        manifest = wellformat.export_doc(doc, out)
        z = zipfile.ZipFile(out)
        names = set(z.namelist())
        listed = {e["path"] for e in manifest["entries"]}
        self.assertEqual(names - {"files.json"}, listed)
        self.assertEqual(json.loads(z.read("files.json"))["format"], "wellnotes-bundle")
        for n in ("Bio Zelle.goodnotes", "Bio Zelle.pdf", "Bio Zelle.md", "Notizen/notizen.md",
                  "Notizen/lernkarten.json", "Notizen/lernkarten.md", "voice/01-Merksatz.ogg",
                  "P-ascii/bild-01.txt", "P-ascii/seite-01.txt"):
            self.assertIn(n, names)
        md = z.read("Bio Zelle.md").decode()
        self.assertIn("Mitochondrien = Kraftwerk", md)
        self.assertIn("```text", md)
        self.assertIn("voice/01-Merksatz.ogg", md)
        self.assertEqual(z.read("voice/01-Merksatz.ogg"), b"OggS-fake")
        back = wellformat.import_doc(out)
        self.assertEqual(back.notes, doc.notes)
        self.assertEqual(back.cards[0]["front"], "Kraftwerk der Zelle?")
        media_el = [e for e in back.pages[0].elements if e.kind == "image" and e.media]
        self.assertEqual(media_el[0].media_type, "audio")
        self.assertEqual(back.attachments[media_el[0].media], b"OggS-fake")

    def test_ascii_art_shape(self):
        import cairo
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 200, 100)
        cr = cairo.Context(surf)
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        cr.set_source_rgb(0, 0, 0)
        cr.rectangle(0, 0, 100, 100)
        cr.fill()
        art = wellformat.ascii_art(surf, cols=20).splitlines()
        self.assertTrue(art[0].startswith("@" * 10))
        self.assertLessEqual(max(len(line) for line in art), 20)

    def test_import_via_library_entry_point(self):
        out = os.path.join(self.tmp, "Bio.wellnotes")
        wellformat.export_doc(self._doc(), out)
        doc = fileformat.import_file(out)
        self.assertEqual(doc.title, "Bio Zelle")
        self.assertTrue(doc.notes)


class MediaTests(unittest.TestCase):
    def test_types(self):
        self.assertEqual(media.media_type_for("a.MP4"), "video")
        self.assertEqual(media.media_type_for("a.ogg"), "audio")
        self.assertIsNone(media.media_type_for("a.pdf"))

    def test_audio_poster_is_png(self):
        self.assertTrue(media.audio_poster("x.ogg", 12).startswith(b"\x89PNG"))

    @unittest.skipUnless(media.office_available(), "LibreOffice fehlt")
    def test_office_document_becomes_pdf_pages(self):
        tmp = tempfile.mkdtemp(prefix="wn-office-")
        try:
            src = os.path.join(tmp, "Vortrag.odt")
            # Minimal ODF text document.
            with zipfile.ZipFile(src, "w") as z:
                z.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
                z.writestr("META-INF/manifest.xml", '<?xml version="1.0"?><manifest:manifest xmlns:manifest='
                           '"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
                           '<manifest:file-entry manifest:full-path="/" manifest:media-type='
                           '"application/vnd.oasis.opendocument.text"/><manifest:file-entry manifest:full-path='
                           '"content.xml" manifest:media-type="text/xml"/></manifest:manifest>')
                z.writestr("content.xml", '<?xml version="1.0"?><office:document-content xmlns:office='
                           '"urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text='
                           '"urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2"><office:body>'
                           '<office:text><text:p>Hallo Folie</text:p></office:text></office:body>'
                           '</office:document-content>')
            doc = fileformat.import_file(src)
            self.assertEqual(len(doc.pages), 1)
            self.assertEqual(doc.pages[0].background.kind, "pdf")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
