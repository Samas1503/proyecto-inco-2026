#!/usr/bin/env bash
# Instala el acceso directo "SBC Inventarios" en el menú de aplicaciones
# del usuario actual (~/.local/share/applications). No usa sudo ni toca
# nada fuera del home. Resuelve las rutas absolutas en el momento de la
# instalación, así que si movés el proyecto hay que volver a correrlo.
#
#   ./instalar-acceso-directo.sh
#
set -euo pipefail

DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PLANTILLA="$DIR/SBC Inventarios.desktop"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DESTINO="$APPS/SBC Inventarios.desktop"

if [ ! -f "$PLANTILLA" ]; then
    echo "Error: no se encontró la plantilla '$PLANTILLA'." >&2
    exit 1
fi
chmod +x "$DIR/ejecutar.sh" 2>/dev/null || true
mkdir -p "$APPS"

# Escapa & | \ en la ruta para usarla dentro de sed.
DIR_SED="$(printf '%s' "$DIR" | sed 's/[\\&|]/\\&/g')"
sed -e "s|@FRONTEND_DIR@|$DIR_SED|g" \
    -e "s|^Icon=.*\$|Icon=$DIR_SED/icono.svg|" \
    "$PLANTILLA" > "$DESTINO"
chmod +x "$DESTINO"

echo "Instalado: $DESTINO"
echo "  Exec: $DIR/ejecutar.sh"
echo "  Icon: $DIR/icono.svg"

if command -v desktop-file-validate >/dev/null 2>&1; then
    if desktop-file-validate "$DESTINO"; then
        echo "Validación (.desktop): OK"
    else
        echo "Advertencia: desktop-file-validate reportó problemas." >&2
    fi
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS" || true
fi

echo
echo "'SBC Inventarios' debería aparecer en el menú de aplicaciones"
echo "(si tarda, cerrá sesión o esperá unos segundos)."
echo "Para desinstalar: rm \"$DESTINO\""
