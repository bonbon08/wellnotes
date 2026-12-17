#!/usr/bin/env bash
# Builds a native Arch Linux package from the current working tree
# (uncommitted changes included) with packaging/arch/PKGBUILD.
#
#   ./scripts/build-arch.sh [OUTDIR]        # default: dist/arch
#
# Version: on a clean checkout of tag vX.Y.Z it is X.Y.Z, otherwise a test
# version that pacman sorts after the last release, e.g. 0.6.0.r3.g1a2b3c4
# (+ .dYYYYmmddHHMM with uncommitted changes).  Prints the package path last.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$(realpath -m "${1:-$REPO/dist/arch}")"
cd "$REPO"

if [[ $EUID -eq 0 ]]; then
    echo "makepkg darf nicht als root laufen." >&2
    exit 1
fi

base="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' wellnotes/__init__.py)"
dirty=""
git diff --quiet HEAD -- . 2>/dev/null || dirty=1
[[ -n "$(git ls-files --others --exclude-standard)" ]] && dirty=1
if [[ -z "$dirty" ]] && git describe --exact-match --tags HEAD 2>/dev/null | grep -qx "v$base"; then
    ver="$base"
else
    count="$(git rev-list --count "v$base..HEAD" 2>/dev/null || git rev-list --count HEAD)"
    ver="$base.r$count.g$(git rev-parse --short=7 HEAD)"
    [[ -n "$dirty" ]] && ver="$ver.d$(date +%Y%m%d%H%M)"
fi

work="$(mktemp -d /tmp/wellnotes-pkg-XXXXXX)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/wellnotes-$ver" "$OUT"
# Tracked and new (not ignored) files, as they are on disk.
git ls-files -z --cached --others --exclude-standard | while IFS= read -r -d '' f; do
    [[ -e "$f" ]] && printf '%s\0' "$f"
done | tar --null -T - -cf - | tar -xf - -C "$work/wellnotes-$ver"
tar -czf "$work/wellnotes-$ver.tar.gz" -C "$work" "wellnotes-$ver"
rm -rf "$work/wellnotes-$ver"

sed -e "s/^pkgver=.*/pkgver=$ver/" \
    -e "s|^source=.*|source=(\"wellnotes-$ver.tar.gz\")|" \
    -e "s/^sha256sums=.*/sha256sums=('SKIP')/" \
    packaging/arch/PKGBUILD >"$work/PKGBUILD"

(cd "$work" && PKGDEST="$OUT" SRCDEST="$work" BUILDDIR="$work/build" makepkg -f --nodeps --noconfirm >&2)
pkg="$(ls -t "$OUT"/wellnotes-"$ver"-*.pkg.tar.zst | head -1)"
echo "$pkg"
