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

from wellnotes import ai, fileformat, mathrender, render  # noqa: E402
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


class TextHitTest(unittest.TestCase):
    """A click on the same line but away from the written words starts a new text box."""

    def setUp(self):
        from wellnotes.model import Text
        self.t = Text("Hallo Welt", 100, 100, 600, size=28)
        self.t.h = 40
        self.width = render.text_used_width(self.t)

    def test_click_on_the_words_edits_them(self):
        from wellnotes import render
        self.assertTrue(render.text_hit(self.t, 105, 110))

    def test_click_far_right_on_same_line_starts_new_text(self):
        from wellnotes import render
        self.assertFalse(render.text_hit(self.t, 100 + self.width + 200, 110))

    def test_click_just_after_the_words_still_edits(self):
        from wellnotes import render
        self.assertTrue(render.text_hit(self.t, 100 + self.width + 3, 110))

    def test_click_outside_vertical_range_misses(self):
        from wellnotes import render
        self.assertFalse(render.text_hit(self.t, 105, 400))

    def test_empty_box_is_never_hit(self):
        from wellnotes import render
        from wellnotes.model import Text
        self.assertFalse(render.text_hit(Text("", 100, 100, 600, size=28), 105, 110))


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

    def test_anthropic_study_sheet_uses_api_answer(self):
        seen = {}

        def fake_post(url, headers, body):
            seen.update(url=url, key=headers.get("x-api-key"), model=body["model"])
            return {"content": [{"type": "text", "text": "# Kraft\n\n$$F = m a$$"}]}
        cfg = ai.Config(provider="anthropic", images=True)
        md = ai.send(cfg, [{"type": "text", "text": "Seite 1"}], "Physik", "sk-test", post=fake_post)
        self.assertEqual(md, "# Kraft\n\n$$F = m a$$")
        self.assertTrue(seen["url"].endswith("/v1/messages"))
        self.assertEqual(seen["key"], "sk-test")
        self.assertEqual(seen["model"], ai.PROVIDERS["anthropic"]["model"])

    def test_study_sheet_needs_key_for_cloud_providers_only(self):
        with self.assertRaises(ai.AIError):
            ai.study_sheet(self.doc, ai.Config(provider="anthropic"), "", post=lambda u, h, b: {})
        with self.assertRaises(ai.AIError):
            ai.study_sheet(self.doc, ai.Config(provider="openai"), "", post=lambda u, h, b: {})

    def test_api_error_message_is_passed_on(self):
        import urllib.error

        def failing(url, headers, body):
            raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, io.BytesIO(
                json.dumps({"error": {"message": "invalid x-api-key"}}).encode()))
        with self.assertRaises(ai.AIError) as cm:
            ai.study_sheet(self.doc, ai.Config(provider="anthropic"), "bad", post=failing)
        self.assertIn("401", str(cm.exception))
        self.assertIn("invalid x-api-key", str(cm.exception))

    def test_provider_defaults(self):
        r = ai.Config(provider="ollama").resolved()
        self.assertEqual((r["kind"], r["url"], r["key"]), ("openai", "http://localhost:11434/v1", False))
        r = ai.Config(provider="openai", base_url="https://example.org/v1/").resolved()
        self.assertEqual(r["url"], "https://example.org/v1")
        self.assertEqual(r["model"], ai.PROVIDERS["openai"]["model"])

    def test_openai_compatible_and_ollama_over_http(self):
        """Real HTTP round trip against a local stand-in for an OpenAI-compatible server."""
        import http.server
        import threading
        seen = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append((self.path, self.headers.get("Authorization"), body))
                out = json.dumps({"choices": [{"message": {"content": "## Lernzettel\n$E=mc^2$"}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/v1" % srv.server_address[1]
        try:
            blocks = [{"type": "text", "text": "Seite 1:\nKraft"},
                      {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}}]
            md = ai.send(ai.Config(provider="openai", base_url=base, model="m1"), blocks, "Physik", "sk-x")
            self.assertEqual(md, "## Lernzettel\n$E=mc^2$")
            path, auth, body = seen[-1]
            self.assertEqual(path, "/v1/chat/completions")
            self.assertEqual(auth, "Bearer sk-x")
            self.assertEqual(body["model"], "m1")
            self.assertEqual(body["messages"][0]["role"], "system")
            img = body["messages"][1]["content"][-1]
            self.assertEqual(img["type"], "image_url")
            self.assertTrue(img["image_url"]["url"].startswith("data:image/jpeg;base64,"))

            md = ai.send(ai.Config(provider="ollama", base_url=base, model="llava"), blocks, "Physik", "")
            self.assertTrue(md.startswith("## Lernzettel"))
            self.assertIsNone(seen[-1][1])  # no Authorization header without a key
            self.assertEqual(seen[-1][2]["model"], "llava")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_unreachable_server_gives_clear_error(self):
        with self.assertRaises(ai.AIError) as cm:
            ai.send(ai.Config(provider="ollama", base_url="http://127.0.0.1:9/v1"),
                    [{"type": "text", "text": "x"}], "Physik", "")
        self.assertIn("Keine Verbindung", str(cm.exception))

    def test_sheet_can_be_typeset_into_a_notebook(self):
        md = "# Kraft\n\nFormel: $F = m \\cdot a$\n\n$$E = mc^2$$"
        sheet = Document("Lernzettel")
        sheet.pages = fileformat.markdown_pages(sheet, md, None)
        self.assertGreaterEqual(len(sheet.pages), 1)


class NextcloudTlsTest(unittest.TestCase):
    """A Nextcloud server with a self-signed certificate: refused by default, allowed with the switch."""

    @classmethod
    def setUpClass(cls):
        import http.server
        import ssl
        import subprocess
        import threading
        cls.dir = tempfile.mkdtemp(prefix="wn-tls-")
        cert, key = os.path.join(cls.dir, "c.pem"), os.path.join(cls.dir, "k.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=localhost",
                        "-keyout", key, "-out", cert], check=True, capture_output=True)

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_PROPFIND(self):
                body = (b'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"></d:multistatus>')
                self.send_response(207)
                self.send_header("Content-Type", "application/xml")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        cls.srv.socket = ctx.wrap_socket(cls.srv.socket, server_side=True)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "https://127.0.0.1:%d" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_self_signed_refused_by_default(self):
        from wellnotes import sync
        backend = sync.WebDavBackend(self.url, "u", "p", "WellNotes")
        with self.assertRaises(sync.SyncError) as cm:
            backend.list()
        self.assertIn("Verbindung fehlgeschlagen", str(cm.exception))

    def test_self_signed_accepted_with_switch(self):
        from wellnotes import sync
        backend = sync.WebDavBackend(self.url, "u", "p", "WellNotes", insecure=True)
        self.assertEqual(backend.list(), {})


if __name__ == "__main__":
    unittest.main()
