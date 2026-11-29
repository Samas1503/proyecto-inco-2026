#!/usr/bin/env bash
# Construye el .deb de sbc-inventarios a partir del binario PyInstaller
# ya compilado en frontend/binario/sbc-inventarios.
#
#   ./construir-deb.sh [version]        # default 1.1.0
#
# Es idempotente: regenera el staging y el .deb en cada corrida, y se
# autolocaliza (puede invocarse desde cualquier cwd).
#
# Requiere:
#   - frontend/binario/sbc-inventarios   (correr ../../compilar-ejecutable.sh)
#   - dpkg-deb en PATH
#
# Salida: frontend/binario/sbc-inventarios_<version>_amd64.deb
#
# Estructura instalada por el paquete:
#   /opt/sbc-inventarios/sbc-inventarios                          binario
#   /opt/sbc-inventarios/icono.svg                                ícono
#   /usr/bin/sbc-inventarios                                      lanzador (sh)
#   /usr/share/applications/sbc-inventarios.desktop               entrada de menú
#   /usr/share/icons/hicolor/scalable/apps/sbc-inventarios.svg    ícono tema
#
# Este mismo script corre en CI (job linux de .github/workflows/
# ejecutables.yml): allí se le pasa la versión derivada del tag.

set -euo pipefail

SCRIPT="$(readlink -f "$0")"
DIR="$(dirname "$SCRIPT")"                    # frontend/packaging/debian
FRONTEND="$(dirname "$(dirname "$DIR")")"     # frontend/
BINARIO_DIR="$FRONTEND/binario"
BIN="$BINARIO_DIR/sbc-inventarios"

VERSION="${1:-${VERSION:-1.1.0}}"
ARCH="amd64"
PKG="sbc-inventarios_${VERSION}_${ARCH}"
STAGING="$BINARIO_DIR/deb-build/$PKG"
DEB="$BINARIO_DIR/$PKG.deb"

if [ ! -x "$BIN" ]; then
    echo "Error: no existe el binario $BIN" >&2
    echo "Compilalo primero con: $FRONTEND/compilar-ejecutable.sh" >&2
    exit 1
fi
if ! command -v dpkg-deb >/dev/null 2>&1; then
    echo "Error: dpkg-deb no está en PATH (¿instalar dpkg?)." >&2
    exit 1
fi

# --- staging -----------------------------------------------------------------
rm -rf "$STAGING"
mkdir -p \
    "$STAGING/DEBIAN" \
    "$STAGING/opt/sbc-inventarios" \
    "$STAGING/usr/bin" \
    "$STAGING/usr/share/applications" \
    "$STAGING/usr/share/icons/hicolor/scalable/apps"

# Metadata (el control versionado usa __VERSION__ como placeholder)
sed "s/__VERSION__/$VERSION/" "$DIR/DEBIAN/control" > "$STAGING/DEBIAN/control"
install -m 755 "$DIR/DEBIAN/postinst" "$STAGING/DEBIAN/postinst"

# Payload
install -m 755 "$BIN" "$STAGING/opt/sbc-inventarios/sbc-inventarios"
install -m 644 "$FRONTEND/icono.svg" "$STAGING/opt/sbc-inventarios/icono.svg"
install -m 755 "$DIR/usr/bin/sbc-inventarios" "$STAGING/usr/bin/sbc-inventarios"
install -m 644 "$DIR/usr/share/applications/sbc-inventarios.desktop" \
    "$STAGING/usr/share/applications/sbc-inventarios.desktop"
install -m 644 "$FRONTEND/icono.svg" \
    "$STAGING/usr/share/icons/hicolor/scalable/apps/sbc-inventarios.svg"

# --- build -------------------------------------------------------------------
rm -f "$DEB"
dpkg-deb --root-owner-group --build "$STAGING" "$DEB"

echo
echo "Listo: $DEB"
dpkg-deb --info "$DEB" | sed 's/^/  /'
echo
echo "Probá instalarlo (o en un contenedor Debian/Ubuntu sin sudo):"
echo "  docker run --rm -v $BINARIO_DIR:/pkg ubuntu:24.04 \\"
echo "    sh -c 'dpkg -i /pkg/$PKG.deb && sbc-inventarios --help'"
