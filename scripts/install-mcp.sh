#!/usr/bin/env bash
# Richtet den WellNotes-MCP-Server ein: eigene venv mit dem mcp-Paket,
# Registrierung bei Claude Code (falls installiert) und Ausgabe der
# Konfiguration für Claude Desktop.
#
#   ./scripts/install-mcp.sh
#
# Die Systempakete bleiben unberührt (kein --break-system-packages nötig).

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${XDG_DATA_HOME:-$HOME/.local/share}/wellnotes-mcp"
PY="$VENV/bin/python"

if ! command -v python3 >/dev/null; then
    echo "Fehler: python3 wurde nicht gefunden." >&2
    exit 1
fi

echo "==> venv anlegen in $VENV"
# System packages stay visible (PyGObject/cairo render page pictures for get_note).
python3 -m venv --system-site-packages "$VENV"

echo "==> mcp-Paket installieren"
"$PY" -m pip install --upgrade pip >/dev/null
"$PY" -m pip install "mcp>=1.2,<2"

echo "==> Server testen"
PYTHONPATH="$REPO" "$PY" -m wellnotes.mcp_server --help >/dev/null
echo "    ok"

if command -v claude >/dev/null; then
    echo "==> Claude Code: Server registrieren"
    claude mcp remove wellnotes -s user >/dev/null 2>&1 || true
    claude mcp add wellnotes -s user -e PYTHONPATH="$REPO" -- "$PY" -m wellnotes.mcp_server
    echo "    ok (Claude Code neu starten)"
else
    echo "==> Claude Code nicht gefunden, Schritt übersprungen"
fi

cat <<EOF

==> Claude Desktop: folgenden Block in claude_desktop_config.json unter "mcpServers" eintragen:

    "wellnotes": {
      "command": "$PY",
      "args": ["-m", "wellnotes.mcp_server"],
      "env": {"PYTHONPATH": "$REPO"}
    }

Fertig.
EOF
