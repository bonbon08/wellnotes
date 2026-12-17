"""Font installation for text boxes (no display needed).

    python3 -m unittest tests/test_fonts.py
"""

import glob
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from wellnotes import fonts  # noqa: E402


def sample_font():
    for pattern in ("/usr/share/fonts/**/*.ttf", "/usr/share/fonts/**/*.otf"):
        found = sorted(glob.glob(pattern, recursive=True))
        if found:
            return found[0]
    return None


class FontTests(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp(prefix="wn-fonts-")
        self.old = os.environ.get("XDG_DATA_HOME")
        os.environ["XDG_DATA_HOME"] = self.data
        self.src_dir = tempfile.mkdtemp(prefix="wn-fontsrc-")

    def tearDown(self):
        if self.old is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = self.old
        shutil.rmtree(self.data, ignore_errors=True)
        shutil.rmtree(self.src_dir, ignore_errors=True)

    def test_install_list_remove(self):
        src = sample_font()
        if src is None:
            self.skipTest("no system font available")
        copy = os.path.join(self.src_dir, "Meine Schrift.ttf")
        shutil.copyfile(src, copy)
        self.assertEqual(fonts.installed(), [])
        family = fonts.install(copy)
        self.assertTrue(family)
        installed = fonts.installed()
        self.assertEqual([f["file"] for f in installed], ["Meine Schrift.ttf"])
        self.assertEqual(installed[0]["family"], family)
        # installing the same file again does not create a duplicate
        fonts.install(copy)
        self.assertEqual(len(fonts.installed()), 1)
        fonts.remove("Meine Schrift.ttf")
        self.assertEqual(fonts.installed(), [])

    def test_rejects_other_file_types(self):
        bad = os.path.join(self.src_dir, "notiz.txt")
        with open(bad, "w") as f:
            f.write("x")
        with self.assertRaises(ValueError):
            fonts.install(bad)


if __name__ == "__main__":
    unittest.main()
