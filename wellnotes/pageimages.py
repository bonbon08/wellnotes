"""Render notebook pages to PNG files (used by the MCP server).

Run as ``python3 -m wellnotes.pageimages NOTEBOOK OUT_DIR PAGE...`` when the
calling interpreter has no PyGObject (the MCP venv); prints the written paths
as JSON.
"""

import json
import os
import sys

WIDTH = 1240  # px, enough to read handwriting


def render_pages(path, out_dir, pages, width=WIDTH):
    """Write ``page-N.png`` for the 1-based ``pages`` and return {N: path}.  Existing files are reused."""
    from . import fileformat, render
    os.makedirs(out_dir, exist_ok=True)
    wanted = {n: os.path.join(out_dir, "page-%d.png" % n) for n in pages}
    if all(os.path.exists(p) for p in wanted.values()):
        return wanted
    doc = fileformat.load(path)
    res = render.ResourceCache(doc)
    for n, out in wanted.items():
        if os.path.exists(out) or not 1 <= n <= len(doc.pages):
            continue
        page = doc.pages[n - 1]
        surf = render.page_surface(page, res, width / page.width)
        tmp = out + ".tmp"
        surf.write_to_png(tmp)
        os.replace(tmp, out)
    return {n: p for n, p in wanted.items() if os.path.exists(p)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path, out_dir, pages = argv[0], argv[1], [int(a) for a in argv[2:]]
    print(json.dumps({str(k): v for k, v in render_pages(path, out_dir, pages).items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
