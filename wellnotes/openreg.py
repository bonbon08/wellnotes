"""Which notebooks the running WellNotes windows have open.

Every running app writes its own list (one file per process) whenever its tabs
change.  The MCP server checks all lists before changing a notebook: an open
app keeps the notebook in memory and autosaves it, so an outside change would
be overwritten or would overwrite the app's work.  Files of processes that no
longer exist are ignored and removed, so a crashed app does not block anything.
"""

import glob
import json
import os


def _dir():
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "wellnotes", "open")


def publish(paths):
    """Store the absolute paths of this process's open notebooks (called by the app)."""
    folder = _dir()
    path = os.path.join(folder, "%d.json" % os.getpid())
    try:
        os.makedirs(folder, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"paths": sorted({os.path.realpath(p) for p in paths})}, f)
        os.replace(tmp, path)
    except OSError:
        pass  # the list is advisory; never fail the UI over it


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def is_open(path):
    """True if a running WellNotes window currently has ``path`` open."""
    wanted = os.path.realpath(path)
    for entry in glob.glob(os.path.join(_dir(), "*.json")):
        try:
            pid = int(os.path.basename(entry)[:-len(".json")])
        except ValueError:
            continue
        if not _pid_alive(pid):
            try:
                os.remove(entry)
            except OSError:
                pass
            continue
        try:
            with open(entry, encoding="utf-8") as f:
                if wanted in json.load(f).get("paths", []):
                    return True
        except (OSError, ValueError):
            continue
    return False
