#!/usr/bin/env bash
# Builds a native Arch package of the current state and publishes it in the
# own pacman repository [Own-server] (srv152:/srv/archrepo = pkg.chaos.lan).
# Older WellNotes versions are removed from the repository.
#
#   ./scripts/publish-arch.sh
#
# Then install/update on a PC with ~/wellnotes-update.sh (or pacman).

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOST="${ARCHREPO_HOST:-bonbon@192.168.1.152}"
DIR="${ARCHREPO_DIR:-/srv/archrepo}"
DB="${ARCHREPO_DB:-Own-server.db.tar.zst}"

pkg="$("$REPO/scripts/build-arch.sh" | tail -1)"
name="$(basename "$pkg")"
echo "==> Paket: $name"

echo "==> Hochladen nach $HOST:$DIR"
scp -q "$pkg" "$HOST:$DIR/$name"

echo "==> Repo aktualisieren"
ssh "$HOST" bash -s -- "$DIR" "$DB" "$name" <<'EOF'
set -euo pipefail
dir="$1"; db="$2"; new="$3"
cd "$dir"
chmod 644 "$new"
repo-add -q -R "$db" "$new"   # -R: alte WellNotes-Pakete aus Repo und Ordner entfernen
for f in wellnotes-*.pkg.tar.zst; do
    [ "$f" = "$new" ] || rm -f "$f"
done
ls -l wellnotes-*.pkg.tar.zst
EOF
echo "==> Fertig: http://pkg.chaos.lan/archrepo/$name"
