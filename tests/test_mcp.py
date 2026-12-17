"""MCP server tests without a display.  Needs the ``mcp`` package:

    python3 -m unittest tests/test_mcp.py
"""

import asyncio
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from wellnotes import mcp_server

SAMPLE = os.path.join(ROOT, "Feinschliffe.goodnotes")


def make_wellnotes_file(path, title, pages, signature=None):
    """A notebook as WellNotes writes it: wellnotes.json with the model, no GoodNotes events."""
    meta = {"format": "wellnotes", "version": 1, "title": title, "pages": pages}
    if signature is not None:
        meta["gn_signature"] = signature
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("index.events.pb", b"")
        z.writestr("wellnotes.json", json.dumps(meta))


def text_page(width, height, elements):
    return {"width": width, "height": height, "background": {"kind": "lined"}, "elements": elements}


class LibraryTestCase(unittest.TestCase):
    def setUp(self):
        self.lib = tempfile.mkdtemp(prefix="wn-mcp-")
        self.old_env = os.environ.get("WELLNOTES_LIBRARY")
        os.environ["WELLNOTES_LIBRARY"] = self.lib
        os.makedirs(os.path.join(self.lib, "Physik"))
        self.heft = os.path.join(self.lib, "Physik", "Mechanik.goodnotes")
        make_wellnotes_file(self.heft, "Mechanik", [
            text_page(100, 200, [
                {"kind": "text", "text": "Newton: F = m a", "x": 10, "y": 50},
                {"kind": "text", "text": "Einleitung", "x": 10, "y": 5},
                {"kind": "stroke", "points": []},
                {"kind": "image", "att": "x"},
            ]),
            text_page(100, 200, [{"kind": "stroke", "points": []}]),
        ], signature=hashlib.sha1(b"").hexdigest())

    def tearDown(self):
        if self.old_env is None:
            os.environ.pop("WELLNOTES_LIBRARY", None)
        else:
            os.environ["WELLNOTES_LIBRARY"] = self.old_env
        shutil.rmtree(self.lib, ignore_errors=True)


class ReadTests(LibraryTestCase):
    def test_list_finds_notebooks_in_subfolders(self):
        res = mcp_server.list_notebooks()
        self.assertEqual(res["library"], os.path.realpath(self.lib))
        self.assertEqual(len(res["notebooks"]), 1)
        nb = res["notebooks"][0]
        self.assertEqual(nb["path"], os.path.join("Physik", "Mechanik.goodnotes"))
        self.assertEqual((nb["title"], nb["pages"], nb["source"]), ("Mechanik", 2, "wellnotes"))

    def test_list_folder_filter(self):
        self.assertEqual(mcp_server.list_notebooks("Physik")["notebooks"][0]["title"], "Mechanik")
        self.assertEqual(len(mcp_server.list_notebooks(".")["notebooks"]), 1)
        with self.assertRaises(ValueError):
            mcp_server.list_notebooks("Chemie")

    def test_get_notebook_text_in_reading_order(self):
        nb = mcp_server.get_notebook(os.path.join("Physik", "Mechanik.goodnotes"))
        first = nb["pages"][0]
        self.assertEqual(first["text"], "Einleitung\n\nNewton: F = m a")
        self.assertEqual((first["strokes"], first["images"]), (1, 1))
        self.assertEqual(first["background"], "lined")

    def test_get_notebook_page_selection(self):
        nb = mcp_server.get_notebook("Physik/Mechanik.goodnotes", pages=[2])
        self.assertEqual([p["page"] for p in nb["pages"]], [2])
        self.assertEqual(nb["page_count"], 2)
        with self.assertRaises(ValueError):
            mcp_server.get_notebook("Physik/Mechanik.goodnotes", pages=[3])

    def test_search_finds_text_with_snippet(self):
        res = mcp_server.search_notebooks("newton")
        self.assertEqual(len(res["hits"]), 1)
        hit = res["hits"][0]
        self.assertEqual((hit["page"], hit["title"]), (1, "Mechanik"))
        self.assertIn("F = m a", hit["snippet"])
        self.assertFalse(res["truncated"])

    def test_search_handwriting_not_matched_and_limit(self):
        self.assertEqual(mcp_server.search_notebooks("zzz")["hits"], [])
        with self.assertRaises(ValueError):
            mcp_server.search_notebooks("  ")


class SafetyTests(LibraryTestCase):
    def test_rejects_paths_outside_library(self):
        outside = os.path.join(tempfile.mkdtemp(prefix="wn-outside-"), "geheim.goodnotes")
        make_wellnotes_file(outside, "geheim", [text_page(1, 1, [])])
        try:
            with self.assertRaises(ValueError):
                mcp_server.get_notebook(outside)
            with self.assertRaises(ValueError):
                mcp_server.get_notebook(os.path.join("..", os.path.basename(os.path.dirname(outside)),
                                                     "geheim.goodnotes"))
            with self.assertRaises(ValueError):
                mcp_server.list_notebooks("..")
        finally:
            shutil.rmtree(os.path.dirname(outside), ignore_errors=True)

    def test_rejects_non_notebook_files(self):
        with open(os.path.join(self.lib, "notiz.txt"), "w") as f:
            f.write("x")
        with self.assertRaises(ValueError):
            mcp_server.get_notebook("notiz.txt")

    def test_hidden_temp_files_are_skipped(self):
        make_wellnotes_file(os.path.join(self.lib, ".wellnotes-tmp.goodnotes"), "tmp", [text_page(1, 1, [])])
        self.assertEqual(len(mcp_server.list_notebooks()["notebooks"]), 1)


class FallbackTests(LibraryTestCase):
    def test_stale_signature_falls_back_to_goodnotes_data(self):
        make_wellnotes_file(os.path.join(self.lib, "alt.goodnotes"), "alt", [text_page(1, 1, [])],
                            signature="0" * 40)
        nb = mcp_server.get_notebook("alt.goodnotes")
        self.assertEqual(nb["source"], "goodnotes")

    def test_real_goodnotes_export(self):
        if not os.path.exists(SAMPLE):
            self.skipTest("sample notebook not present")
        shutil.copy(SAMPLE, os.path.join(self.lib, "Feinschliffe.goodnotes"))
        nb = mcp_server.get_notebook("Feinschliffe.goodnotes")
        self.assertGreater(nb["page_count"], 0)
        self.assertIn(nb["source"], ("wellnotes", "goodnotes"))


class ServerTests(LibraryTestCase):
    """End-to-end: start the server as a subprocess and talk MCP over stdio."""

    def _session_tools(self, extra_args):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "wellnotes.mcp_server"] + extra_args,
            env={**os.environ, "PYTHONPATH": ROOT, "WELLNOTES_LIBRARY": self.lib,
                 "XDG_CONFIG_HOME": os.path.join(self.lib, "..", "no-config-" + os.path.basename(self.lib))},
        )

        async def run():
            async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                tools = {t.name: t for t in (await session.list_tools()).tools}
                res = await session.call_tool("search_notebooks", {"query": "newton"})
                self.assertFalse(res.isError)
                self.assertIn("Newton", res.content[0].text)
                return tools

        return asyncio.run(run())

    def test_stdio_client_reads_only_by_default(self):
        tools = self._session_tools([])
        self.assertEqual(set(tools), {"list_notebooks", "get_notebook", "search_notebooks", "get_note",
                                      "get_note_page"})
        for t in tools.values():
            self.assertTrue(t.annotations.readOnlyHint)

    def test_stdio_client_sees_write_tool_with_allow_write(self):
        tools = self._session_tools(["--allow-write"])
        self.assertIn("add_text_box", tools)
        self.assertFalse(tools["add_text_box"].annotations.readOnlyHint)
        self.assertIn("add_note", tools)


class WriteTests(LibraryTestCase):
    def setUp(self):
        super().setUp()
        self.state = tempfile.mkdtemp(prefix="wn-state-")
        self.cache = tempfile.mkdtemp(prefix="wn-cache-")
        self.env = {k: os.environ.get(k) for k in ("XDG_STATE_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_STATE_HOME"] = self.state
        os.environ["XDG_CACHE_HOME"] = self.cache

    def tearDown(self):
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.state, ignore_errors=True)
        shutil.rmtree(self.cache, ignore_errors=True)
        super().tearDown()

    def _publish_open(self, pid, paths):
        from wellnotes import openreg
        os.makedirs(openreg._dir(), exist_ok=True)
        with open(os.path.join(openreg._dir(), "%d.json" % pid), "w") as f:
            json.dump({"paths": paths}, f)

    def test_add_text_box_keeps_goodnotes_data(self):
        with zipfile.ZipFile(self.heft) as z:
            events_before = z.read("index.events.pb")
        res = mcp_server.add_text_box(os.path.join("Physik", "Mechanik.goodnotes"), 2, "Neuer Satz", x=100, y=80)
        self.assertEqual(res["page"], 2)
        nb = mcp_server.read_notebook(self.heft)
        self.assertEqual(nb["source"], "wellnotes")  # signature still matches
        self.assertEqual(nb["pages"][1]["text"], "Neuer Satz")
        with zipfile.ZipFile(self.heft) as z:
            self.assertEqual(z.read("index.events.pb"), events_before)
            self.assertEqual(len(nb["pages"]), 2)

    def test_add_refused_while_open_in_app(self):
        self._publish_open(os.getpid(), [self.heft])
        with self.assertRaises(ValueError):
            mcp_server.add_text_box("Physik/Mechanik.goodnotes", 1, "x")

    def test_stale_open_entry_does_not_block(self):
        self._publish_open(999999, [self.heft])  # no such process: the app has gone
        mcp_server.add_text_box("Physik/Mechanik.goodnotes", 1, "frei")
        self.assertIn("frei", mcp_server.read_notebook(self.heft)["pages"][0]["text"])

    def test_refuses_bad_input(self):
        with self.assertRaises(ValueError):
            mcp_server.add_text_box("Physik/Mechanik.goodnotes", 1, "   ")
        with self.assertRaises(ValueError):
            mcp_server.add_text_box("Physik/Mechanik.goodnotes", 9, "x")
        with self.assertRaises(ValueError):
            mcp_server.add_text_box("Physik/Mechanik.goodnotes", 1, "x", x=5000)

    def test_refuses_goodnotes_only_notebook(self):
        make_wellnotes_file(os.path.join(self.lib, "alt.goodnotes"), "alt", [text_page(10, 10, [])],
                            signature="0" * 40)
        with self.assertRaises(ValueError):
            mcp_server.add_text_box("alt.goodnotes", 1, "x")


class NoteTests(LibraryTestCase):
    """get_note / get_note_page / add_note: notebooks by name, with page pictures."""

    def setUp(self):
        super().setUp()
        self.cache = tempfile.mkdtemp(prefix="wn-cache-")
        self.state = tempfile.mkdtemp(prefix="wn-state-")
        self.env = {k: os.environ.get(k) for k in ("XDG_STATE_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_CACHE_HOME"] = self.cache
        os.environ["XDG_STATE_HOME"] = self.state
        text = {"kind": "text", "id": "T1", "text": "Ohmsches Gesetz", "x": 60, "y": 60, "w": 500, "size": 28,
                "color": [0, 0, 0, 1], "font": "Sans"}
        page = {"id": "P1", "width": 1091.35, "height": 1543.46,
                "background": {"kind": "lined", "color": [1, 1, 1], "att": None, "index": 0}, "elements": [text]}
        self.elektro = os.path.join(self.lib, "Elektro.goodnotes")
        make_wellnotes_file(self.elektro, "Elektrizität", [page, dict(page, id="P2", elements=[])],
                            signature=hashlib.sha1(b"").hexdigest())

    def tearDown(self):
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.cache, ignore_errors=True)
        shutil.rmtree(self.state, ignore_errors=True)
        super().tearDown()

    def test_find_by_title_file_name_or_path(self):
        for name in ("Elektrizität", "elektro", "Elektro.goodnotes"):
            self.assertEqual(mcp_server.find_notebook(name), os.path.realpath(self.elektro))
        with self.assertRaises(ValueError):
            mcp_server.find_notebook("Gibt es nicht")

    def test_get_note_returns_text_and_page_pictures(self):
        res = mcp_server.get_note("Elektrizität")
        self.assertEqual(res["page_count"], 2)
        self.assertIn("Ohmsches Gesetz", res["text"])
        for page in res["pages"]:
            self.assertTrue(page["image"] and os.path.isfile(page["image"]), page)
            with open(page["image"], "rb") as f:
                self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")

    def test_get_note_page_only_one_page(self):
        res = mcp_server.get_note_page("Elektrizität", 2)
        self.assertEqual([p["page"] for p in res["pages"]], [2])
        with self.assertRaises(ValueError):
            mcp_server.get_note_page("Elektrizität", 3)

    def test_add_note_appends_empty_page(self):
        res = mcp_server.add_note("Elektrizität")
        self.assertEqual(res["page"], 3)
        nb = mcp_server.read_notebook(self.elektro)
        self.assertEqual(len(nb["pages"]), 3)
        self.assertEqual(nb["pages"][2]["strokes"] + nb["pages"][2]["images"], 0)
        self.assertEqual(nb["pages"][2]["background"], "lined")


class OcrTests(LibraryTestCase):
    def setUp(self):
        super().setUp()
        self.cache = tempfile.mkdtemp(prefix="wn-cache-")
        self.old_cache = os.environ.get("XDG_CACHE_HOME")
        os.environ["XDG_CACHE_HOME"] = self.cache

    def tearDown(self):
        if self.old_cache is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = self.old_cache
        shutil.rmtree(self.cache, ignore_errors=True)
        super().tearDown()

    def test_run_stores_text_and_get_notebook_returns_it(self):
        from types import SimpleNamespace as NS
        from wellnotes import ocr

        stroke = {"kind": "stroke", "points": [[1, 2, 0.5]], "width": 2, "color": [0, 0, 0, 1]}
        doc = NS(id="DOC-1", pages=[NS(id="PAGE-1", width=100, height=200,
                                       elements=[NS(kind="stroke", to_json=lambda: stroke)])])
        calls = []
        real_png, real_rec = ocr._stroke_png, ocr.recognize_png
        ocr._stroke_png = lambda page: b"png"
        ocr.recognize_png = lambda png, lang: calls.append(lang) or "Handschrift Test"
        try:
            ocr._run(doc, "deu+eng")
            ocr._run(doc, "deu+eng")  # second run: cached, no new recognition
        finally:
            ocr._stroke_png, ocr.recognize_png = real_png, real_rec
        self.assertEqual(calls, ["deu+eng"])

        # the MCP side finds the cache via the same page key
        page_json = {"id": "PAGE-1", "width": 100, "height": 200, "elements": [stroke]}
        key = ocr.key_for_page_json(page_json, "deu+eng")
        self.assertEqual(ocr.load_text("DOC-1", "PAGE-1", key), "Handschrift Test")
        self.assertIsNone(ocr.load_text("DOC-1", "PAGE-1", "other-key"))

    def test_handwriting_text_appears_in_search(self):
        from wellnotes import ocr
        stroke = {"kind": "stroke", "points": [[1, 2, 0.5]], "width": 2, "color": [0, 0, 0, 1]}
        page = {"id": "P-1", "width": 100, "height": 200, "background": {"kind": "blank"}, "elements": [stroke]}
        path = os.path.join(self.lib, "Hand.goodnotes")
        meta = {"format": "wellnotes", "version": 1, "id": "NB-1", "title": "Hand", "pages": [page]}
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("index.events.pb", b"")
            z.writestr("wellnotes.json", json.dumps({**meta, "gn_signature": hashlib.sha1(b"").hexdigest()}))
        ocr._store("NB-1", "P-1", ocr.key_for_page_json(page, ocr.DEFAULT_LANG), "Gleichung x")

        hits = mcp_server.search_notebooks("gleichung")["hits"]
        self.assertEqual([(h["path"], h["page"], h["from"]) for h in hits],
                         [("Hand.goodnotes", 1, "handwriting (OCR)")])
        self.assertEqual(mcp_server.get_notebook("Hand.goodnotes")["pages"][0]["handwriting_text"], "Gleichung x")

if __name__ == "__main__":
    unittest.main()
