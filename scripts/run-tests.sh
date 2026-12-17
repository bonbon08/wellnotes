#!/usr/bin/env bash
# Runs all WellNotes tests: the headless ones and the UI tests (GTK Broadway,
# a fresh display server per test file).  Used locally and by GitHub Actions.
#
#   ./scripts/run-tests.sh            # everything
#   ./scripts/run-tests.sh --no-ui    # without the UI tests
#
# The MCP tests need the `mcp` package: set MCP_PYTHON to an interpreter that
# has it (default: the venv from scripts/install-mcp.sh, else python3).

set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"
UI=1
[[ "${1:-}" == "--no-ui" ]] && UI=0

MCP_PYTHON="${MCP_PYTHON:-}"
if [[ -z "$MCP_PYTHON" ]]; then
    venv="${XDG_DATA_HOME:-$HOME/.local/share}/wellnotes-mcp/bin/python"
    if [[ -x "$venv" ]]; then MCP_PYTHON="$venv"; else MCP_PYTHON=python3; fi
fi

TMP="$(mktemp -d /tmp/wn-tests-XXXXXX)"
trap 'rm -rf "$TMP"' EXIT
export XDG_CACHE_HOME="$TMP/cache" XDG_DATA_HOME="$TMP/data" XDG_STATE_HOME="$TMP/state"
export WELLNOTES_SHOTS="$TMP/shots"


failed=()

run() {  # name, command...
    local name="$1"; shift
    echo "::group::$name"
    if "$@"; then
        echo "::endgroup::"
        echo "ok    $name"
    else
        echo "::endgroup::"
        echo "FAIL  $name"
        failed+=("$name")
    fi
}

run core   timeout 600 python3 tests/test_core.py
run fonts  timeout 600 python3 tests/test_fonts.py
run ideas  timeout 600 python3 tests/test_ideas.py
run mcp    timeout 600 "$MCP_PYTHON" -m unittest tests/test_mcp.py

ui_test() {  # test file
    local display=":$((20 + RANDOM % 70))"
    gtk4-broadwayd "$display" >"$TMP/broadway.log" 2>&1 &
    local bpid=$!
    sleep 1
    rm -rf "$TMP/lib" && mkdir -p "$TMP/lib"
    local out="$TMP/out.log" rc
    GDK_BACKEND=broadway BROADWAY_DISPLAY="$display" WELLNOTES_LIBRARY="$TMP/lib" \
        timeout 600 python3 tests/harness.py "$1" >"$out" 2>&1
    rc=$?
    grep -E "^(ok|FAIL) |FAILURES|Traceback" "$out"
    if ! kill -0 "$bpid" 2>/dev/null; then
        echo "Broadway ist abgestürzt:"; tail -5 "$TMP/broadway.log"; rc=1
    fi
    kill "$bpid" 2>/dev/null; wait "$bpid" 2>/dev/null
    grep -q "^FAILURES: none" "$out" || rc=1
    [[ $rc -ne 0 ]] && tail -40 "$out"
    return $rc
}

if [[ $UI -eq 1 ]]; then
    for t in tests/ui_*.py; do
        run "$(basename "$t" .py)" ui_test "$t"
    done
fi

echo
if [[ ${#failed[@]} -eq 0 ]]; then
    echo "Alle Tests erfolgreich."
else
    echo "Fehlgeschlagen: ${failed[*]}"
    exit 1
fi
