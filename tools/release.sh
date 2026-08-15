#!/usr/bin/env bash
# Builds the Linux release tarball, and optionally publishes it to GitHub.
#
#   ./tools/release.sh             build dist/soliloquia-<version>-linux-x86_64.tar.gz
#   ./tools/release.sh --publish   build it, then create the GitHub release
#
# Unlike tools/install.sh this one runs here, on a checkout with uv and the dev
# dependencies, so it is free to use them.
#
# The tarball carries three things beside the app itself: the icon, the
# launcher entry generated from core/strings.py, and install.sh to put both in
# place. Nothing in it knows where it will be extracted.

set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"

publish=false
case "${1:-}" in
    --publish) publish=true ;;
    '') ;;
    *)
        echo "usage: $0 [--publish]" >&2
        exit 2
        ;;
esac

version=$(uv run python -c 'import tomllib,pathlib
print(tomllib.loads(pathlib.Path("pyproject.toml").read_text())["project"]["version"])')
staged="dist/soliloquia"
tarball="dist/soliloquia-$version-linux-x86_64.tar.gz"

echo "==> suite"
uv run pytest -q

echo "==> build"
rm -rf build "$staged"
uv run pyinstaller soliloquia.spec

echo "==> desktop entry and icon"
uv run python tools/desktop_entry.py >"$staged/soliloquia.desktop"
cp src/assets/icon.png "$staged/icon.png"
cp tools/install.sh "$staged/install.sh"
chmod +x "$staged/install.sh"

# desktop-file-validate is not installed everywhere, and its absence is not a
# reason to fail a build -- but where it exists it catches a malformed entry
# that would otherwise be ignored in silence by the desktop environment.
if command -v desktop-file-validate >/dev/null 2>&1; then
    desktop-file-validate "$staged/soliloquia.desktop"
    echo "    entry validates"
fi

echo "==> tarball"
rm -f "$tarball"
tar czf "$tarball" -C dist soliloquia
echo "    $tarball ($(du -h "$tarball" | cut -f1))"

if [ "$publish" = false ]; then
    echo
    echo "Built, not published. Re-run with --publish to create the release."
    exit 0
fi

if ! command -v gh >/dev/null 2>&1; then
    echo "error: gh is not installed -- upload $tarball by hand, or install it" >&2
    exit 1
fi

echo "==> github release v$version"
gh release create "v$version" "$tarball" \
    --title "Soliloquia $version" \
    --notes "Linux x86_64 build.

Extract, then run \`./install.sh\` inside the folder to add Soliloquia to your
application menu. \`./install.sh --uninstall\` removes it again. The app itself
runs from \`./soliloquia\` without installing anything."
