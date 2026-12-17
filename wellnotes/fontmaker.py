"""Make a font from your own handwriting.

Every character is drawn with the pen in a box; the strokes are kept (so the
font can be edited later) and turned into a TrueType font with fontTools.
Each pen segment becomes a small capsule-shaped contour; all contours run in
the same direction, so overlaps simply fill (non-zero winding).

Storage: ``$XDG_DATA_HOME/wellnotes/handschrift/<id>.json`` with
``{"name", "width", "glyphs": {char: [[[x, y], …], …]}}`` in font units
(1000 per em, y pointing down from the ascender line).
"""

import json
import math
import os
import re
import tempfile

UPM = 1000
ASCENT = 800  # baseline sits this far below the top of the drawing box
DESCENT = 200
X_HEIGHT = 480
CAP_HEIGHT = 700
SIDE_BEARING = 60
SPACE_WIDTH = 320
DEFAULT_WIDTH = 60.0  # stroke width in font units
CAP_STEPS = 6  # points per round cap

CHARSETS = [
    ("Kleinbuchstaben", "abcdefghijklmnopqrstuvwxyzäöüß"),
    ("Großbuchstaben", "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ"),
    ("Ziffern", "0123456789"),
    ("Zeichen", ".,:;!?-–+=/()\"'%&@#*<>[]€$_"),
]
ALL_CHARS = "".join(c for _, cs in CHARSETS for c in cs)


def store_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "wellnotes", "handschrift")


def _slug(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "Handschrift"


def list_projects():
    folder = store_dir()
    out = []
    if os.path.isdir(folder):
        for n in sorted(os.listdir(folder)):
            if n.endswith(".json"):
                try:
                    with open(os.path.join(folder, n), encoding="utf-8") as f:
                        d = json.load(f)
                    out.append({"file": n, "name": d.get("name") or n[:-5], "count": len(d.get("glyphs", {}))})
                except (OSError, ValueError):
                    continue
    return out


def load_project(name):
    try:
        with open(os.path.join(store_dir(), _slug(name) + ".json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return {"name": d.get("name") or name, "width": float(d.get("width") or DEFAULT_WIDTH),
            "glyphs": {k: v for k, v in (d.get("glyphs") or {}).items() if v}}


def save_project(project):
    os.makedirs(store_dir(), exist_ok=True)
    path = os.path.join(store_dir(), _slug(project["name"]) + ".json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False)
    os.replace(tmp, path)
    return path


# ----------------------------------------------------------------------
# geometry

def simplify(points, tol=4.0):
    """Douglas-Peucker on [(x, y)]."""
    if len(points) < 3:
        return list(points)
    (ax, ay), (bx, by) = points[0], points[-1]
    dx, dy = bx - ax, by - ay
    ll = math.hypot(dx, dy)
    best, idx = -1.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        if ll == 0:
            d = math.hypot(px - ax, py - ay)
        else:
            d = abs(dy * px - dx * py + bx * ay - by * ax) / ll
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [points[0], points[-1]]
    return simplify(points[:idx + 1], tol)[:-1] + simplify(points[idx:], tol)


def _area(poly):
    return sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))) / 2


def _circle(cx, cy, r, n=12):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _capsule(a, b, r):
    ax, ay = a
    bx, by = b
    ang = math.atan2(by - ay, bx - ax)
    pts = []
    # cap around b, from +90° to -90° relative to the direction, then around a
    for k in range(CAP_STEPS + 1):
        t = ang + math.pi / 2 - math.pi * k / CAP_STEPS
        pts.append((bx + r * math.cos(t), by + r * math.sin(t)))
    for k in range(CAP_STEPS + 1):
        t = ang - math.pi / 2 - math.pi * k / CAP_STEPS
        pts.append((ax + r * math.cos(t), ay + r * math.sin(t)))
    return pts


def outline(strokes, width):
    """Contours (font units, y up from the baseline) for a glyph drawn as ``strokes``."""
    r = width / 2
    contours = []
    for stroke in strokes:
        pts = simplify([(p[0], ASCENT - p[1]) for p in stroke])
        if len(pts) == 1 or (len(pts) == 2 and math.dist(pts[0], pts[1]) < 1):
            contours.append(_circle(pts[0][0], pts[0][1], r))
            continue
        for a, b in zip(pts, pts[1:]):
            if math.dist(a, b) >= 0.5:
                contours.append(_capsule(a, b, r))
    # TrueType wants outer contours clockwise (negative area in y-up coordinates).
    return [c[::-1] if _area(c) > 0 else c for c in contours]


def _bounds(contours):
    xs = [p[0] for c in contours for p in c]
    return (min(xs), max(xs)) if xs else (0, 0)


# ----------------------------------------------------------------------
# font

def build_font(project, path):
    """Write a TrueType font for ``project`` to ``path``.  Returns the family name."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    family = project["name"].strip() or "Handschrift"
    width = float(project.get("width") or DEFAULT_WIDTH)
    order = [".notdef", "space"]
    cmap = {32: "space"}
    glyphs = {}
    metrics = {}

    empty = TTGlyphPen(None)
    glyphs[".notdef"] = empty.glyph()
    metrics[".notdef"] = (SPACE_WIDTH, 0)
    glyphs["space"] = TTGlyphPen(None).glyph()
    metrics["space"] = (SPACE_WIDTH, 0)

    for ch, strokes in sorted(project["glyphs"].items()):
        if len(ch) != 1 or not strokes:
            continue
        contours = outline(strokes, width)
        x0, x1 = _bounds(contours)
        shift = SIDE_BEARING - x0
        pen = TTGlyphPen(None)
        for c in contours:
            pen.moveTo((round(c[0][0] + shift), round(c[0][1])))
            for x, y in c[1:]:
                pen.lineTo((round(x + shift), round(y)))
            pen.closePath()
        name = "uni%04X" % ord(ch)
        order.append(name)
        cmap[ord(ch)] = name
        glyphs[name] = pen.glyph()
        metrics[name] = (round(x1 - x0 + 2 * SIDE_BEARING), SIDE_BEARING)

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=-DESCENT)
    ps = re.sub(r"[^A-Za-z0-9-]", "", family) or "Handschrift"
    fb.setupNameTable({"familyName": family, "styleName": "Regular", "uniqueFontIdentifier": ps + "-Regular",
                       "fullName": family, "psName": ps + "-Regular", "version": "Version 1.0",
                       "manufacturer": "WellNotes"})
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=-DESCENT, sTypoLineGap=200, usWinAscent=ASCENT + 100,
                usWinDescent=DESCENT + 100, sxHeight=X_HEIGHT, sCapHeight=CAP_HEIGHT, achVendID="WELL")
    fb.setupPost()
    fb.save(path)
    return family


def install(project):
    """Build the font, install it for WellNotes (and the rest of the desktop) and return its family."""
    from . import fonts
    with tempfile.TemporaryDirectory(prefix="wellnotes-font-") as tmp:
        path = os.path.join(tmp, _slug(project["name"]) + ".ttf")
        build_font(project, path)
        old = os.path.join(fonts.font_dir(), os.path.basename(path))
        if os.path.exists(old):
            os.remove(old)  # replace the previous version instead of adding "Name 2"
        return fonts.install(path)
