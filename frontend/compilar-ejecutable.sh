#!/usr/bin/env bash
# Compila la versión local del SBC en un ejecutable único (PyInstaller
# --onefile): corre sin necesidad de Python ni del repo.
#
#   ./compilar-ejecutable.sh
#
# Salida en binario/ (gitignoreado, regenerable):
#   - sbc-inventarios                       ejecutable para esta plataforma
#   - sbc-inventarios-linux-<arch>.tar.gz   paquete de distribución
#     (binario + config.js de ejemplo + LEEME.md), listo para adjuntar
#     a un GitHub Release.
#
# Usa el venv del proyecto (../.venv) si existe; si no, crea uno de build
# desechable en binario/.build-venv. Instala PyInstaller ahí si falta.
# Es idempotente y se autolocaliza: puede correrse desde cualquier cwd.
#
# Correrlo tras cada actualización del frontend (ver README.md, "Regenerar")
# para que el binario distribuible incluya la web nueva.

set -euo pipefail

SCRIPT="$(readlink -f "$0")"
DIR="$(dirname "$SCRIPT")"            # frontend/
RAIZ="$(dirname "$DIR")"              # raíz del repo
SALIDA="$DIR/binario"
NOMBRE="sbc-inventarios"
PYINSTALLER_VERSION="6.22.3"

# --- intérprete de build -----------------------------------------------------
# Prioridad: .venv del repo. Si no existe, venv desechable dentro de binario/.
if [ -x "$RAIZ/.venv/bin/python" ]; then
    VENV="$RAIZ/.venv"
else
    VENV="$SALIDA/.build-venv"
    if [ ! -x "$VENV/bin/python" ]; then
        echo "No hay .venv en el repo; creando venv de build en $VENV"
        mkdir -p "$SALIDA"
        python3 -m venv "$VENV"
    fi
fi
PY="$VENV/bin/python"

# --- PyInstaller -------------------------------------------------------------
if ! "$PY" -c "import PyInstaller" 2>/dev/null; then
    echo "Instalando PyInstaller $PYINSTALLER_VERSION en $VENV ..."
    "$PY" -m pip install --quiet "pyinstaller==$PYINSTALLER_VERSION"
fi
echo "PyInstaller: $("$PY" -m PyInstaller --version)  (venv: $VENV)"

# --- compilación --------------------------------------------------------------
echo "Compilando $NOMBRE (onefile) desde $DIR ..."
"$PY" -m PyInstaller \
    --onefile \
    --name "$NOMBRE" \
    --clean \
    --noconfirm \
    --distpath "$SALIDA" \
    --workpath "$SALIDA/build" \
    --specpath "$SALIDA" \
    --add-data "$DIR/index.html:." \
    --add-data "$DIR/config.js:." \
    --add-data "$DIR/icono.svg:." \
    --add-data "$DIR/assets:assets" \
    "$DIR/servir.py"

BIN="$SALIDA/$NOMBRE"
chmod +x "$BIN"

# --- paquete de distribución --------------------------------------------------
PLAT="$(uname -s | tr '[:upper:]' '[:lower:]')-$(uname -m)"   # ej. linux-x86_64
PKG="$NOMBRE-$PLAT"
TARBALL="$SALIDA/$PKG.tar.gz"

rm -rf "$SALIDA/$PKG"
mkdir -p "$SALIDA/$PKG"
cp "$BIN" "$SALIDA/$PKG/$NOMBRE"
cp "$DIR/config.js" "$SALIDA/$PKG/config.js"   # copia de ejemplo (la extrae sola igual)
cat > "$SALIDA/$PKG/LEEME.md" <<'LEEME'
# SBC Inventarios — programa local (ejecutable)

Dashboard web del SBC empaquetado como ejecutable único: **no necesita
Python ni instalar nada**. Solo requiere conexión a internet (la app
consulta el backend configurado en `config.js`; por defecto el deploy de
producción en Vercel).

## Uso

```bash
chmod +x sbc-inventarios     # solo la primera vez
./sbc-inventarios            # abre http://localhost:8080 en el navegador
```

La ventana de terminal que queda abierta **es** el servidor: cerrarla o
Ctrl+C lo detiene. Si el puerto 8080 está ocupado usa el siguiente libre.

Opciones (iguales a las de servir.py):

```bash
./sbc-inventarios --puerto 9000      # otro puerto preferido
./sbc-inventarios --sin-navegador    # no abrir navegador (servidores/SSH)
```

## Cambiar el backend

En el primer arranque el programa copia `config.js` junto al ejecutable.
Editalo (hay una línea lista para descomentar que apunta a
`http://localhost:8000`) y reiniciá el programa. Si la carpeta del
ejecutable no es escribible, la copia se crea en
`~/.config/sbc-inventarios/config.js`.

## Sin entorno gráfico

Sin DISPLAY el programa no se rompe: avisa y te deja la URL para abrir a
mano desde otra máquina o navegador.
LEEME

tar -C "$SALIDA" -czf "$TARBALL" "$PKG"
rm -rf "$SALIDA/$PKG"

# --- resumen -------------------------------------------------------------------
echo
echo "Listo:"
ls -lh "$BIN" "$TARBALL" | awk '{print "  " $5 "  " $9}'
echo
echo "Probalo con:  $BIN --sin-navegador"
echo "Distribuible: $TARBALL"
