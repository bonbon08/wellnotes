"""Core tests without a display: PDF import/save, formulas and AI study sheets.

    python3 -m unittest tests/test_core.py
"""

import io
import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk  # noqa: E402,F401  (initialises GTK types)

import cairo  # noqa: E402

from wellnotes import ai, fileformat, mathrender  # noqa: E402
from wellnotes.model import Document, Image, Page, Stroke, clone_elements  # noqa: E402


def make_pdf(path, pages=3, text="Physik Heft"):
    """A small multi-page PDF with extractable text."""
    surf = cairo.PDFSurface(path, 595, 842)
    cr = cairo.Context(surf)
    for i in range(pages):
        cr.select_font_face("Sans")
        cr.set_font_size(24)
        cr.move_to(60, 100)
        cr.show_text("%s %d" % (text, i + 1))
        cr.show_page()
    surf.finish()


class PdfNotebookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wn-core-")
        self.pdf = os.path.join(self.tmp, "heft.pdf")
        make_pdf(self.pdf, pages=3)

    def test_plain_pdf_pages_point_at_original_pdf(self):
        doc = fileformat.import_file(self.pdf)
        self.assertEqual(len(doc.pages), 3)
        out = os.path.join(self.tmp, "heft.goodnotes")
        fileformat.save(doc, out)
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            # One copy of the PDF, no per-page template PDFs.
            att_files = [n for n in names if n.startswith("attachments/")]
            self.assertEqual(len(att_files), 1)
            self.assertLess(os.path.getsize(out), 2 * os.path.getsize(self.pdf) + 100_000)
            self.assertEqual(z.testzip(), None)

    def test_round_trip_keeps_pdf_backgrounds(self):
        doc = fileformat.import_file(self.pdf)
        out = os.path.join(self.tmp, "heft.goodnotes")
        fileformat.save(doc, out)
        back = fileformat.load(out)
        self.assertEqual([p.background.index for p in back.pages], [0, 1, 2])
        self.assertTrue(all(p.background.kind == "pdf" for p in back.pages))

    def test_goodnotes_fallback_reads_template_pages(self):
        # Forces the GoodNotes reader (signature mismatch) to check the goodnotes-side template references.
        doc = fileformat.import_file(self.pdf)
        out = os.path.join(self.tmp, "heft.goodnotes")
        fileformat.save(doc, out)
        tampered = os.path.join(self.tmp, "tampered.goodnotes")
        with zipfile.ZipFile(out) as src, zipfile.ZipFile(tampered, "w") as dst:
            for n in src.namelist():
                data = src.read(n)
                if n == "wellnotes.json":
                    meta = json.loads(data)
                    meta["gn_signature"] = "0" * 40
                    data = json.dumps(meta).encode()
                dst.writestr(n, data)
        back = fileformat.load(tampered)
        self.assertEqual(len(back.pages), 3)
        self.assertEqual([p.background.index for p in back.pages], [0, 1, 2])
        self.assertTrue(all(p.background.kind == "pdf" for p in back.pages))

    def test_page_with_text_box_gets_its_own_template(self):
        from wellnotes.model import Text
        doc = fileformat.import_file(self.pdf)
        doc.pages[1].elements.append(Text("Notiz", 50, 50, 200))
        out = os.path.join(self.tmp, "heft.goodnotes")
        fileformat.save(doc, out)
        with zipfile.ZipFile(out) as z:
            att_files = [n for n in z.namelist() if n.startswith("attachments/")]
            self.assertEqual(len(att_files), 2)  # original PDF + one template for the text page

    def test_stroke_pages_round_trip(self):
        doc = Document("Test")
        doc.pages.append(Page(595, 842))
        doc.pages[0].elements.append(Stroke([(10, 10, 0.5), (20, 30, 0.5)], (0, 0, 0, 1), 2.0, "pen", "ball"))
        out = os.path.join(self.tmp, "strokes.goodnotes")
        fileformat.save(doc, out)
        self.assertEqual(len(fileformat.load(out).pages[0].elements), 1)


class FormulaTest(unittest.TestCase):
    def test_png_has_size_and_signature(self):
        data, w, h = mathrender.png(r"\vec{F} = m \cdot \vec{a}", size=28)
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertGreater(w, 28)
        self.assertGreater(h, 0)

    def test_broken_formula_still_renders(self):
        data, w, h = mathrender.png(r"\frac{", size=28)
        self.assertTrue(data.startswith(b"\x89PNG"))

    def test_image_keeps_tex_through_json_and_copies(self):
        im = Image("att1", 1, 2, 30, 10, tex=r"E = mc^2")
        self.assertEqual(Image.from_json(im.to_json()).tex, r"E = mc^2")
        self.assertEqual(im.transformed(lambda x, y: (x + 5, y)).tex, r"E = mc^2")
        self.assertEqual(clone_elements([im])[0].tex, r"E = mc^2")

    def test_plain_image_has_no_tex_key(self):
        self.assertNotIn("tex", Image("a", 0, 0, 1, 1).to_json())
        self.assertIsNone(Image.from_json({"att": "a", "x": 0, "y": 0, "w": 1, "h": 1}).tex)


class StudySheetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wn-ai-")
        self.pdf = os.path.join(self.tmp, "heft.pdf")
        make_pdf(self.pdf, pages=2, text="Kraft ist Masse mal Beschleunigung und wirkt in Richtung der Beschleunigung")
        self.doc = fileformat.import_file(self.pdf)
        self.doc.title = "Physik"
        # Page 2 is handwritten: strokes on top of the PDF page.
        self.doc.pages[1].elements.append(Stroke([(10, 10, 0.5), (50, 60, 0.5)], (0, 0, 0, 1), 2.0, "pen", "ball"))

    def test_collect_sends_text_and_handwriting_images(self):
        blocks, skipped = ai.collect(self.doc, images=True)
        self.assertEqual(skipped, 0)
        texts = [b["text"] for b in blocks if b["type"] == "text"]
        self.assertTrue(any("Masse mal Beschleunigung" in t for t in texts))
        images = [b for b in blocks if b["type"] == "image"]
        self.assertEqual(len(images), 1)  # only the handwritten page
        self.assertEqual(images[0]["source"]["media_type"], "image/jpeg")

    def test_collect_without_images_sends_no_pictures(self):
        blocks, _ = ai.collect(self.doc, images=False)
        self.assertFalse([b for b in blocks if b["type"] == "image"])

    def test_request_shape(self):
        payload = ai.build_request([{"type": "text", "text": "x"}], "Physik")
        self.assertEqual(payload["model"], ai.MODEL)
        self.assertEqual(payload["messages"][0]["role"], "user")
        self.assertIn("Physik", payload["messages"][0]["content"][0]["text"])
        self.assertIn("LaTeX", payload["system"])

    def test_study_sheet_uses_api_answer(self):
        seen = {}

        def fake_post(payload, key):
            seen["key"], seen["model"] = key, payload["model"]
            return {"content": [{"type": "text", "text": "# Kraft\n\n$$F = m a$$"}]}
        md = ai.study_sheet(self.doc, "sk-test", images=True, post=fake_post)
        self.assertEqual(md, "# Kraft\n\n$$F = m a$$")
        self.assertEqual(seen, {"key": "sk-test", "model": ai.MODEL})

    def test_study_sheet_without_key_fails_clearly(self):
        with self.assertRaises(ai.AIError):
            ai.study_sheet(self.doc, "", post=lambda p, k: {})

    def test_api_error_message_is_passed_on(self):
        import urllib.error

        def failing(payload, key):
            body = io.BytesIO(json.dumps({"error": {"message": "invalid x-api-key"}}).encode())
            raise urllib.error.HTTPError(ai.API_URL, 401, "Unauthorized", {}, body)
        with self.assertRaises(ai.AIError) as cm:
            ai.study_sheet(self.doc, "bad", post=failing)
        self.assertIn("401", str(cm.exception))
        self.assertIn("invalid x-api-key", str(cm.exception))

    def test_sheet_can_be_typeset_into_a_notebook(self):
        md = "# Kraft\n\nFormel: $F = m \\cdot a$\n\n$$E = mc^2$$"
        sheet = Document("Lernzettel")
        sheet.pages = fileformat.markdown_pages(sheet, md, None)
        self.assertGreaterEqual(len(sheet.pages), 1)


if __name__ == "__main__":
    unittest.main()
