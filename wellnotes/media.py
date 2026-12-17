"""Videos, voice notes and office documents (PowerPoint & co.).

Videos and voice notes live on the page as images (see ``model.Image``): the
poster picture is what GoodNotes and the PDF export show, the media file is a
separate attachment that WellNotes plays back.  Office documents are converted
to PDF with LibreOffice and imported like any other PDF.
"""

import io
import math
import os
import shutil
import subprocess
import tempfile

import cairo

VIDEO_EXTS = (".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v", ".ogv")
AUDIO_EXTS = (".ogg", ".opus", ".mp3", ".wav", ".m4a", ".flac")
OFFICE_EXTS = (".pptx", ".ppt", ".odp", ".key", ".docx", ".doc", ".odt", ".xlsx", ".ods", ".rtf")
POSTER_W = 640  # pixels


def media_type_for(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    return None


# ----------------------------------------------------------------------
# probing

def duration(path):
    """Length of a media file in seconds, or None if unknown."""
    if shutil.which("ffprobe"):
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                  "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True,
                                 timeout=30, check=False).stdout.strip()
            return float(out)
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    try:
        import gi
        gi.require_version("Gst", "1.0")
        gi.require_version("GstPbutils", "1.0")
        from gi.repository import Gst, GstPbutils
        Gst.init(None)
        info = GstPbutils.Discoverer.new(10 * Gst.SECOND).discover_uri("file://" + os.path.abspath(path))
        return info.get_duration() / Gst.SECOND
    except Exception:
        return None


def fmt_duration(sec):
    if sec is None:
        return ""
    sec = int(round(sec))
    return "%d:%02d" % (sec // 60, sec % 60) if sec < 3600 else "%d:%02d:%02d" % (sec // 3600, sec // 60 % 60,
                                                                                   sec % 60)


def _first_frame_png(path):
    """A frame from about one second into the video as PNG bytes (ffmpeg), or None."""
    if not shutil.which("ffmpeg"):
        return None
    for at in ("1", "0"):
        try:
            out = subprocess.run(["ffmpeg", "-v", "error", "-ss", at, "-i", path, "-frames:v", "1",
                                  "-vf", "scale=%d:-2" % POSTER_W, "-f", "image2pipe", "-vcodec", "png", "-"],
                                 capture_output=True, timeout=60, check=False).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        if out.startswith(b"\x89PNG"):
            return out
    return None


# ----------------------------------------------------------------------
# posters

def _rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def _label(cr, text, x, y, size, color=(1, 1, 1, 1), bold=False):
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    cr.set_source_rgba(*color)
    cr.move_to(x, y)
    cr.show_text(text)


def _ellipsize(cr, text, size, max_w):
    cr.set_font_size(size)
    if cr.text_extents(text).x_advance <= max_w:
        return text
    while text and cr.text_extents(text + "…").x_advance > max_w:
        text = text[:-1]
    return text + "…"


def video_poster(path, name=None):
    """Poster PNG for a video: a frame of it (if ffmpeg is there) with a play button, name and length."""
    name = name or os.path.basename(path)
    frame = _first_frame_png(path)
    if frame:
        src = cairo.ImageSurface.create_from_png(io.BytesIO(frame))
        w, h = src.get_width(), src.get_height()
    else:
        src, w, h = None, POSTER_W, POSTER_W * 9 // 16
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surf)
    if src is not None:
        cr.set_source_surface(src, 0, 0)
        cr.paint()
    else:
        grad = cairo.LinearGradient(0, 0, w, h)
        grad.add_color_stop_rgb(0, 0.16, 0.18, 0.24)
        grad.add_color_stop_rgb(1, 0.08, 0.09, 0.12)
        cr.set_source(grad)
        cr.paint()
    # Darken the bottom for the caption.
    grad = cairo.LinearGradient(0, h * 0.6, 0, h)
    grad.add_color_stop_rgba(0, 0, 0, 0, 0)
    grad.add_color_stop_rgba(1, 0, 0, 0, 0.7)
    cr.set_source(grad)
    cr.rectangle(0, 0, w, h)
    cr.fill()
    r = min(w, h) * 0.13
    cr.arc(w / 2, h / 2, r, 0, 2 * math.pi)
    cr.set_source_rgba(0, 0, 0, 0.55)
    cr.fill_preserve()
    cr.set_source_rgba(1, 1, 1, 0.9)
    cr.set_line_width(max(2, r * 0.08))
    cr.stroke()
    cr.move_to(w / 2 - r * 0.32, h / 2 - r * 0.48)
    cr.line_to(w / 2 + r * 0.52, h / 2)
    cr.line_to(w / 2 - r * 0.32, h / 2 + r * 0.48)
    cr.close_path()
    cr.fill()
    size = max(12, h * 0.055)
    length = fmt_duration(duration(path))
    _label(cr, _ellipsize(cr, name, size, w * 0.75), size * 0.8, h - size * 0.8, size, bold=True)
    if length:
        cr.set_font_size(size)
        _label(cr, length, w - size * 0.8 - cr.text_extents(length).x_advance, h - size * 0.8, size)
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


def audio_poster(name, seconds):
    """Poster PNG for a voice note: a card with a speaker, a waveform and the length."""
    w, h = 520, 120
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surf)
    _rounded(cr, 2, 2, w - 4, h - 4, 22)
    cr.set_source_rgb(0.93, 0.95, 1.0)
    cr.fill_preserve()
    cr.set_source_rgb(0.42, 0.55, 0.9)
    cr.set_line_width(3)
    cr.stroke()
    cx, cy, r = 60, h / 2, 34
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.set_source_rgb(0.27, 0.42, 0.86)
    cr.fill()
    cr.set_source_rgb(1, 1, 1)
    cr.move_to(cx - 10, cy - 15)
    cr.line_to(cx + 16, cy)
    cr.line_to(cx - 10, cy + 15)
    cr.close_path()
    cr.fill()
    # A fixed, pleasant-looking waveform; the real audio is not analysed.
    cr.set_source_rgb(0.42, 0.55, 0.9)
    x = 112
    k = 0
    while x < w - 120:
        amp = 6 + 22 * abs(math.sin(k * 0.7) * math.cos(k * 0.23))
        cr.rectangle(x, cy - amp, 4, amp * 2)
        x += 8
        k += 1
    cr.fill()
    _label(cr, fmt_duration(seconds) or "–", w - 100, cy + 6, 22, (0.15, 0.2, 0.35, 1), bold=True)
    _label(cr, _ellipsize(cr, name, 15, w - 240), 112, h - 12, 15, (0.3, 0.35, 0.5, 1))
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------
# voice recording (GStreamer)

class Recorder:
    """Records the default microphone into an Ogg/Opus file."""

    def __init__(self):
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        Gst.init(None)
        self.Gst = Gst
        fd, self.path = tempfile.mkstemp(prefix="wellnotes-voice-", suffix=".ogg")
        os.close(fd)
        self.pipeline = Gst.parse_launch(
            "autoaudiosrc ! audioconvert ! audioresample ! opusenc ! oggmux ! filesink name=sink")
        self.pipeline.get_by_name("sink").set_property("location", self.path)

    def start(self):
        if self.pipeline.set_state(self.Gst.State.PLAYING) == self.Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("Mikrofon konnte nicht geöffnet werden")

    def stop(self):
        """Finish the file properly (EOS) and return its bytes."""
        Gst = self.Gst
        self.pipeline.send_event(Gst.Event.new_eos())
        bus = self.pipeline.get_bus()
        bus.timed_pop_filtered(5 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
        self.pipeline.set_state(Gst.State.NULL)
        try:
            with open(self.path, "rb") as f:
                return f.read()
        finally:
            self.discard()

    def cancel(self):
        self.pipeline.set_state(self.Gst.State.NULL)
        self.discard()

    def discard(self):
        if os.path.exists(self.path):
            os.unlink(self.path)


# ----------------------------------------------------------------------
# office documents

def office_available():
    return bool(shutil.which("soffice") or shutil.which("libreoffice"))


def office_to_pdf(path):
    """Convert a PowerPoint/Word/… file to PDF bytes with LibreOffice (headless)."""
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        raise RuntimeError("LibreOffice ist nicht installiert (Arch: sudo pacman -S libreoffice-fresh)")
    with tempfile.TemporaryDirectory(prefix="wellnotes-office-") as out:
        # Own profile directory: works while the user has LibreOffice open.
        profile = "file://" + os.path.join(out, "profile")
        proc = subprocess.run([exe, "-env:UserInstallation=" + profile, "--headless", "--convert-to", "pdf",
                               "--outdir", out, path], capture_output=True, text=True, timeout=600, check=False)
        pdf = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + ".pdf")
        if not os.path.exists(pdf):
            raise RuntimeError(proc.stderr.strip() or "Umwandlung in PDF fehlgeschlagen")
        with open(pdf, "rb") as f:
            return f.read()


def temp_media_file(data, name):
    """Write media bytes to a temporary file (for playback) and return its path."""
    ext = os.path.splitext(name or "")[1] or ".bin"
    folder = os.path.join(tempfile.gettempdir(), "wellnotes-media")
    os.makedirs(folder, exist_ok=True)
    import hashlib
    path = os.path.join(folder, hashlib.sha1(data).hexdigest()[:16] + ext)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(data)
    return path
