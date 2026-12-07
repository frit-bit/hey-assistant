#!/usr/bin/env bash
# symlinks `hey` into ~/.local/bin and adds a "Hey" launcher you can bind to a shortcut
set -euo pipefail
HERE="$(dirname "$(readlink -f "$0")")"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
ln -sf "$HERE/hey" "$HOME/.local/bin/hey"
sed "s|@PREFIX@|$HERE|" "$HERE/hey.desktop.in" > "$HOME/.local/share/applications/Hey.desktop"
echo "installed. try: hey --apps   |   hey open firefox"
echo "bind $HERE/hey-popup to a global shortcut for the quick-entry bar"
