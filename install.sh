#!/usr/bin/env bash
set -euo pipefail

PREFIX="${PREFIX:-$HOME/.local}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install -d "$PREFIX/lib/cinnamon-theme-studio" "$PREFIX/bin" \
  "$PREFIX/share/applications" "$PREFIX/share/icons/hicolor/48x48/apps" "$PREFIX/share/icons/hicolor/scalable/apps"

cp -r "$SRC/cinnamon_theme_studio" "$PREFIX/lib/cinnamon-theme-studio/"

cat > "$PREFIX/bin/cinnamon-theme-studio" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$PREFIX/lib/cinnamon-theme-studio\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m cinnamon_theme_studio "\$@"
EOF
chmod +x "$PREFIX/bin/cinnamon-theme-studio"

cp "$SRC/data/cinnamon-theme-studio.desktop" "$PREFIX/share/applications/"
cp "$SRC/data/cinnamon-theme-studio.svg" "$PREFIX/share/icons/hicolor/scalable/apps/cinnamon-theme-studio.svg"
cp "$SRC/data/cinnamon-theme-studio.svg" "$PREFIX/share/icons/hicolor/48x48/apps/cinnamon-theme-studio.svg"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$PREFIX/share/applications" || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q "$PREFIX/share/icons/hicolor" || true
fi

echo "Installato in $PREFIX"
echo "Avvia con: cinnamon-theme-studio   (oppure dal menu Applicazioni > Preferenze)"
