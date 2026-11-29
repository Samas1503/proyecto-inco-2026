#!/usr/bin/env bash
# Lanzador de escritorio de la versión local del SBC.
#
#   ./ejecutar.sh [--puerto N] [--sin-navegador]
#
# Levanta el servidor estático (servir.py), abre el navegador y deja una
# consola de estado a la vista: cerrarla (o Ctrl+C) detiene el servidor.
# Funciona desde cualquier directorio: se autolocaliza.

set -u

SCRIPT="$(readlink -f "$0")"
cd "$(dirname "$SCRIPT")"

# Si se ejecutó sin terminal (ej. doble click directo en un gestor de
# archivos que no abre consola), relanzarse dentro de una para que el
# usuario vea el estado y pueda cerrarlo.
if [ ! -t 1 ] && [ -z "${SBC_EN_TERMINAL:-}" ]; then
    for term in konsole gnome-terminal xfce4-terminal xterm; do
        if command -v "$term" >/dev/null 2>&1; then
            case "$term" in
                gnome-terminal|xfce4-terminal)
                    exec "$term" -- env SBC_EN_TERMINAL=1 "$SCRIPT" "$@" ;;
                *)
                    exec "$term" -e env SBC_EN_TERMINAL=1 "$SCRIPT" "$@" ;;
            esac
        fi
    done
    # Sin emulador de terminal disponible: seguir igual (mejor que fallar).
fi

PYTHON="$(command -v python3 || true)"
if [ -z "$PYTHON" ] && [ -x "../.venv/bin/python" ]; then
    PYTHON="../.venv/bin/python"
fi
if [ -z "$PYTHON" ]; then
    echo "Error: no se encontró python3 en el sistema." >&2
    echo "Instalalo (ej. 'sudo apt install python3') y volvé a intentar." >&2
    read -r -p "Enter para cerrar..." _ 2>/dev/null || true
    exit 1
fi

echo "=== SBC Inventarios — versión local ==="
echo "Esta ventana es el servidor: cerrala o pulsá Ctrl+C para detenerlo."
echo

"$PYTHON" servir.py "$@" &
PID=$!

apagar() {
    echo
    echo "Cerrando el servidor..."
    kill "$PID" 2>/dev/null
}
trap apagar INT TERM HUP

wait "$PID"
EXIT=$?
trap - INT TERM HUP
exit "$EXIT"
