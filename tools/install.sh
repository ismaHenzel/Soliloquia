#!/bin/sh
# Puts Soliloquia in the application menu, or takes it back out.
#
# This script ships inside the release tarball and runs on machines that have
# no Python, no uv and no copy of this repository -- hence plain POSIX sh with
# nothing but coreutils and sed. It is the only piece of the packaging that
# knows where the app was extracted to, which is why the shipped
# soliloquia.desktop leaves its Exec line as a placeholder for it to fill.
#
#   ./install.sh              install for the current user
#   ./install.sh --uninstall  remove what the line above wrote
#
# Everything lands under the user's own data directory: no root, no writes
# outside $HOME.

set -eu

# The token tools/desktop_entry.py leaves behind. Both files have to agree on
# it, and tests/contracts/test_packaging.py is what holds them to it.
PLACEHOLDER='@EXEC@'

APP='soliloquia'
ICON_DIR_SIZE='512x512'

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
data_home=${XDG_DATA_HOME:-$HOME/.local/share}

entry_dir="$data_home/applications"
entry="$entry_dir/$APP.desktop"
icon_dir="$data_home/icons/hicolor/$ICON_DIR_SIZE/apps"
icon="$icon_dir/$APP.png"

refresh_caches() {
    # Both are conveniences: a desktop environment picks the entry up on its
    # own eventually, and some distributions ship neither command.
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$entry_dir" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$data_home/icons/hicolor" >/dev/null 2>&1 || true
    fi
}

uninstall() {
    rm -f "$entry" "$icon"
    refresh_caches
    echo "Removed $entry"
    echo "Removed $icon"
}

install_entry() {
    binary="$here/$APP"
    template="$here/$APP.desktop"

    if [ ! -x "$binary" ]; then
        echo "error: no executable at $binary" >&2
        echo "Run this script from inside the extracted folder." >&2
        exit 1
    fi
    if [ ! -f "$template" ] || [ ! -f "$here/icon.png" ]; then
        echo "error: $template or $here/icon.png is missing" >&2
        exit 1
    fi

    mkdir -p "$entry_dir" "$icon_dir"
    cp -f "$here/icon.png" "$icon"

    # Quoted because the extracted folder may sit under a path with spaces,
    # which an unquoted Exec would split into arguments.
    sed "s|$PLACEHOLDER|\"$binary\"|" "$template" >"$entry"
    chmod 644 "$entry"

    refresh_caches
    echo "Installed $entry"
    echo "Installed $icon"
    echo "Soliloquia should now appear in your application menu."
}

case "${1:-}" in
    --uninstall) uninstall ;;
    '') install_entry ;;
    *)
        echo "usage: $0 [--uninstall]" >&2
        exit 2
        ;;
esac
