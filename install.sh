#!/usr/bin/env bash
set -euo pipefail

PREFIX="${PREFIX:-$HOME/.local}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="cinnamon-theme-studio"

LIB_DIR="$PREFIX/lib/cinnamon-theme-studio"
BIN_DIR="$PREFIX/bin"
APP_DIR="$PREFIX/share/applications"
ICON_DIR="$PREFIX/share/icons/hicolor"

install -d "$LIB_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR/scalable/apps"

cp -r "$SRC/cinnamon_theme_studio" "$LIB_DIR/"
find "$LIB_DIR" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

cat > "$BIN_DIR/cinnamon-theme-studio" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$LIB_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m cinnamon_theme_studio "\$@"
EOF
chmod +x "$BIN_DIR/cinnamon-theme-studio"

cp "$SRC/data/$APP_ID.desktop" "$APP_DIR/$APP_ID.desktop"
cp "$SRC/data/$APP_ID.svg" "$ICON_DIR/scalable/apps/$APP_ID.svg"

if command -v desktop-file-validate >/dev/null 2>&1; then
  desktop-file-validate "$APP_DIR/$APP_ID.desktop"
elif ! head -n 1 "$APP_DIR/$APP_ID.desktop" | grep -q '^\[Desktop Entry\]'; then
  echo "ERRORE: $APP_ID.desktop non valido (manca l'intestazione [Desktop Entry])" >&2
  exit 1
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  if ! update-desktop-database "$APP_DIR" 2>/dev/null; then
    echo "Avviso: update-desktop-database ha segnalato un errore in $APP_DIR" >&2
  fi
fi

if [ -f "$ICON_DIR/index.theme" ] && command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q "$ICON_DIR" || true
fi

echo "Installato in $PREFIX"
"$BIN_DIR/$APP_ID" --list >/dev/null
echo "Verifica OK: il launcher risponde da riga di comando."
echo "Avvia con: $APP_ID   (oppure dal menu Applicazioni > Preferenze)"
