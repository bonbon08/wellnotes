"""Edit a notebook together through a web link.

WellNotes starts a small web server (Python standard library) for one open
notebook.  Anyone with the link can look at the pages in a browser and write
on them with pen, finger or mouse, add text, or erase; the changes go straight
into the open notebook (with undo) and everyone sees the others' changes within
a moment.

- **Local (über den PC)**: the link uses this computer's address in the home
  network, e.g. ``http://192.168.1.20:8765/<token>/``.
- **Via server**: set a public address in the settings (e.g. a reverse proxy or
  tunnel that forwards to the port); the link then starts with that address.

The link contains a random token; requests without it are refused.  Sharing
ends when the dialog stops it or the notebook is closed.
"""

import io
import json
import os
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from gi.repository import GLib

from . import render, settings
from .model import Stroke, Text

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_PX = 1200  # width of the page images sent to browsers
POLL_SECONDS = 25
MAX_BODY = 2_000_000
MAX_POINTS = 5000


def lan_address():
    """This computer's address in the local network (no packet is sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # TEST-NET address, never routed
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def _on_main(fn, *args):
    """Run ``fn`` in the GTK main loop and return its result (called from server threads)."""
    done = threading.Event()
    box = {}

    def run():
        try:
            box["value"] = fn(*args)
        except Exception as e:  # handed to the caller
            box["error"] = e
        done.set()
        return False
    # Default priority: plain idles can starve while GTK keeps drawing (e.g. during an animation).
    GLib.idle_add(run, priority=GLib.PRIORITY_DEFAULT)
    if not done.wait(10):
        raise TimeoutError("WellNotes antwortet nicht")
    if "error" in box:
        raise box["error"]
    return box.get("value")


class CollabSession:
    """Shares one editor's notebook.  ``on_status(text)`` reports visitors in the main loop."""

    def __init__(self, editor, on_status=None):
        self.editor = editor
        self.doc = editor.doc
        self.on_status = on_status
        self.token = secrets.token_urlsafe(12)
        self.rev = 0
        self.cond = threading.Condition()
        self.res = render.ResourceCache(self.doc)  # used by server threads only, under res_lock
        self.res_lock = threading.Lock()
        self.png_cache = {}
        self.visitors = {}
        self.server = None

    # ------------------------------------------------------------------

    def start(self, port=None):
        cfg = settings.get("collab") or {}
        port = int(port if port is not None else cfg.get("port") or 0)
        session = self

        class Handler(_Handler):
            pass
        Handler.session = session
        try:
            self.server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        except OSError:
            self.server = ThreadingHTTPServer(("0.0.0.0", 0), Handler)  # port taken: any free one
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self.url()

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        with self.cond:
            self.rev += 1
            self.cond.notify_all()

    @property
    def running(self):
        return self.server is not None

    def url(self):
        port = self.server.server_address[1]
        public = (settings.get("collab") or {}).get("public_url", "").strip().rstrip("/")
        base = public or "http://%s:%d" % (lan_address(), port)
        return "%s/%s/" % (base, self.token)

    def local_url(self):
        return "http://127.0.0.1:%d/%s/" % (self.server.server_address[1], self.token)

    def changed(self):
        """Called by the editor after every change."""
        with self.cond:
            self.rev += 1
            self.cond.notify_all()

    # ------------------------------------------------------------------
    # state for browsers (server threads)

    def state(self):
        def snap():
            return {"title": self.doc.title, "rev": self.rev,
                    "pages": [{"id": p.id, "w": p.width, "h": p.height, "v": p.version} for p in self.doc.pages]}
        return _on_main(snap)

    def page_png(self, index):
        from .canvas import render_snapshot

        def snap():
            if not 0 <= index < len(self.doc.pages):
                return None
            return render_snapshot(self.doc.pages[index])
        page = _on_main(snap)
        if page is None:
            return None
        key = (page.id, page.version)
        cached = self.png_cache.get(page.id)
        if cached and cached[0] == key:
            return cached[1]
        with self.res_lock:
            surf = render.page_surface(page, self.res, PAGE_PX / page.width)
        buf = io.BytesIO()
        surf.write_to_png(buf)
        data = buf.getvalue()
        self.png_cache[page.id] = (key, data)
        return data

    def wait(self, rev):
        with self.cond:
            self.cond.wait_for(lambda: self.rev != rev or not self.running, timeout=POLL_SECONDS)
            return self.rev

    def seen(self, who):
        new = who not in self.visitors
        self.visitors[who] = time.time()
        if new and self.on_status:
            GLib.idle_add(lambda: self.on_status(self.status_text()) and False)

    def status_text(self):
        now = time.time()
        active = [k for k, t in self.visitors.items() if now - t < 60]
        if not active:
            return "Noch niemand verbunden"
        return "%d Gerät(e) verbunden" % len(active)

    # ------------------------------------------------------------------
    # edits from browsers (applied in the main loop)

    def _page(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self.doc.pages):
            raise ValueError("Seite gibt es nicht")
        return self.doc.pages[index]

    def add_stroke(self, data):
        pts = data.get("points") or []
        if not 1 <= len(pts) <= MAX_POINTS:
            raise ValueError("Ungültiger Strich")
        pts = [(float(p[0]), float(p[1]), min(1.0, max(0.0, float(p[2]) if len(p) > 2 else 0.5))) for p in pts]
        color = [min(1.0, max(0.0, float(c))) for c in (data.get("color") or [0.08, 0.08, 0.1])][:3] + [1.0]
        tool = "highlighter" if data.get("tool") == "highlighter" else "pen"
        width = min(90.0, max(0.5, float(data.get("width") or 2.4)))

        def apply():
            page = self._page(data.get("page"))
            if len(pts) == 1:
                pts.append((pts[0][0] + 0.3, pts[0][1] + 0.3, pts[0][2]))
            stroke = Stroke(pts, color, width, tool, "ball" if tool == "pen" and data.get("ball") else "fountain")
            self.editor.canvas.add_elements(page, [stroke])
        _on_main(apply)

    def add_text(self, data):
        text = str(data.get("text") or "").strip()[:5000]
        if not text:
            raise ValueError("Kein Text")

        def apply():
            page = self._page(data.get("page"))
            x = min(max(0.0, float(data.get("x", 60))), page.width - 40)
            y = min(max(0.0, float(data.get("y", 60))), page.height - 20)
            size = min(140.0, max(8.0, float(data.get("size") or 28)))
            color = tuple(min(1.0, max(0.0, float(c))) for c in (data.get("color") or (0.08, 0.08, 0.1))[:3])
            t = Text(text, x, y, max(120.0, min(page.width * 0.75, page.width - x - 30)), size, color + (1.0,),
                     font=self.editor.tools.text_font)
            self.editor.canvas.add_elements(page, [t])
        _on_main(apply)

    def erase(self, data):
        r = min(100.0, max(2.0, float(data.get("r") or 14)))
        spots = [(float(p[0]), float(p[1])) for p in (data.get("points") or [])][:MAX_POINTS]

        def apply():
            page = self._page(data.get("page"))
            gone = {}
            for e in page.elements:
                if e.kind != "stroke":
                    continue
                b = e.bbox()
                for x, y in spots:
                    if b[0] - r <= x <= b[2] + r and b[1] - r <= y <= b[3] + r and \
                            any((p[0] - x) ** 2 + (p[1] - y) ** 2 <= (r + e.width) ** 2 for p in e.points):
                        gone[e.id] = None
                        break
            if gone:
                self.editor.canvas.replace_elements(page, gone)
        _on_main(apply)


class _Handler(BaseHTTPRequestHandler):
    session = None
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet

    def _route(self):
        parts = urlsplit(self.path)
        segs = [s for s in parts.path.split("/") if s]
        if not segs or not secrets.compare_digest(segs[0], self.session.token):
            return None, None
        return "/".join(segs[1:]), parse_qs(parts.query)

    def _send(self, code, body=b"", ctype="application/json", cache=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser went away (page closed or reloaded)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode())

    def do_GET(self):
        route, query = self._route()
        if route is None:
            return self._send(404, b"Not found", "text/plain")
        self.session.seen(self.client_address[0])
        try:
            if route == "":
                with open(os.path.join(HERE, "web", "collab.html"), "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            if route == "state":
                return self._json(self.session.state())
            if route == "events":
                rev = int((query.get("rev") or ["0"])[0])
                return self._json({"rev": self.session.wait(rev)})
            if route.startswith("page/") and route.endswith(".png"):
                png = self.session.page_png(int(route[5:-4]))
                if png is None:
                    return self._send(404, b"", "text/plain")
                return self._send(200, png, "image/png", cache=True)
        except (ValueError, TimeoutError) as e:
            return self._json({"error": str(e)}, 400)
        return self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        route, _ = self._route()
        if route is None:
            return self._send(404, b"Not found", "text/plain")
        self.session.seen(self.client_address[0])
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._json({"error": "zu groß"}, 413)
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            action = {"stroke": self.session.add_stroke, "text": self.session.add_text,
                      "erase": self.session.erase}.get(route)
            if action is None:
                return self._send(404, b"Not found", "text/plain")
            action(data)
        except (ValueError, TypeError, KeyError, TimeoutError) as e:
            return self._json({"error": str(e)}, 400)
        return self._json({"ok": True, "rev": self.session.rev})
