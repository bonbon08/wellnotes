"""Custom fonts for text boxes: installed into a WellNotes folder under the user's font directory."""

import filecmp
import os
import re
import shutil
import subprocess

SUFFIXES = (".ttf", ".otf")
BUILTIN = ("Sans", "Serif", "Monospace")


def font_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "fonts", "WellNotes")


def _family(path):
    """First family name of a font file (fontconfig's view), or the file name as fallback."""
    try:
        out = subprocess.run(["fc-scan", "--format", "%{family}\n", path], capture_output=True, text=True,
                             timeout=10, check=False).stdout
        name = out.strip().splitlines()[0].split(",")[0].strip()
        if name:
            return name
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    return os.path.splitext(os.path.basename(path))[0]


def _refresh():
    """Make fontconfig and Pango see the current font folder."""
    folder = font_dir()
    if shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f", folder], capture_output=True, timeout=120, check=False)
    try:
        import gi

        gi.require_version("PangoCairo", "1.0")
        from gi.repository import PangoCairo

        PangoCairo.FontMap.get_default().changed()
    except (ImportError, ValueError):
        pass  # no GTK here (e.g. tests); the new font appears after the next start


def installed():
    """[{"file", "family"}] for every font WellNotes installed."""
    folder = font_dir()
    if not os.path.isdir(folder):
        return []
    return [{"file": n, "family": _family(os.path.join(folder, n))}
            for n in sorted(os.listdir(folder)) if n.lower().endswith(SUFFIXES)]


def install(src):
    """Copy a font file into the WellNotes font folder and return its family name."""
    if not src.lower().endswith(SUFFIXES):
        raise ValueError("Nur .ttf- und .otf-Schriften werden unterstützt")
    folder = font_dir()
    os.makedirs(folder, exist_ok=True)
    name = re.sub(r"[^\w.\- ]", "", os.path.basename(src)) or "schrift.ttf"
    dst = os.path.join(folder, name)
    n = 2
    base, ext = os.path.splitext(dst)
    # Same name with different content gets a new name; identical content is reused.
    while os.path.exists(dst) and not filecmp.cmp(src, dst, shallow=False):
        dst = "%s %d%s" % (base, n, ext)
        n += 1
    if not os.path.exists(dst):
        shutil.copyfile(src, dst)
    _refresh()
    return _family(dst)


def remove(file_name):
    path = os.path.join(font_dir(), os.path.basename(file_name))
    if os.path.isfile(path):
        os.remove(path)
    _refresh()
