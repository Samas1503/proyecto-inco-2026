#!/usr/bin/env python3
"""Programa local del dashboard web del SBC.

Modo script (solo necesita Python 3):

    python3 servir.py [puerto]        # default 8080 (busca uno libre si está ocupado)
    python3 servir.py --puerto 9000 --sin-navegador
    ./ejecutar.sh                     # lanzador de escritorio (recomendado)

Modo binario (PyInstaller, ver compilar-ejecutable.sh):

    ./sbc-inventarios                 # idéntico, sin necesitar Python instalado

Sirve la copia estática de la web React (build exacto de web/), abre el
navegador por defecto y muestra el estado del backend configurado en
config.js (por defecto apunta al deploy en Vercel). Ctrl+C lo detiene.

En modo binario los estáticos viajan dentro del ejecutable (sys._MEIPASS) y
config.js se copia junto al binario en el primer arranque para que siga
siendo editable por el usuario; si esa carpeta no es escribible se usa
~/.config/sbc-inventarios/config.js (Linux/macOS) o
%APPDATA%\\sbc-inventarios\\config.js (Windows).
"""

import argparse
import functools
import http.server
import os
import re
import shutil
import signal
import socket
import socketserver
import sys
import webbrowser

PUERTO_PREFERIDO = 8080
INTENTOS_PUERTO = 50  # si el preferido está ocupado, prueba los siguientes
URL_BACKEND_LOCAL = "http://localhost:8000"
NOMBRE_CONFIG = "config.js"

# Ruta del config.js efectivamente servido. En modo binario la fija main()
# con la copia editable extraída junto al ejecutable; en modo script queda
# None y se sirve el config.js del propio directorio, como siempre.
CONFIG_SERVIDO = None


def es_binario_frozen():
    """True si corre empaquetado por PyInstaller (onefile/onedir)."""
    return bool(getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None))


def directorio_programa():
    """Carpeta del programa: la del .py en modo script, la del .exe en binario."""
    if es_binario_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def directorio_estaticos():
    """Carpeta con la web a servir.

    En modo binario PyInstaller la descomprime en sys._MEIPASS (temporal y de
    solo lectura); en modo script es el directorio de este archivo.
    """
    if es_binario_frozen():
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def armar_pdeathsig(ppid_inicial):
    """Linux: pide al kernel un SIGTERM si muere el proceso padre.

    En PyInstaller --onefile el ejecutable visible es un extractor que
    lanza este proceso como hijo. Si el usuario mata ese padre (kill,
    gestor de tareas, cierre abrupto), sin esto el servidor quedaba
    huérfano con el puerto tomado. PR_SET_PDEATHSIG hace que el hijo
    reciba SIGTERM cuando el padre desaparece. No-op fuera de Linux o en
    modo script (ahí el padre es la shell / ejecutar.sh, que ya gestiona
    el apagado).
    """
    if not es_binario_frozen() or not sys.platform.startswith("linux"):
        return
    try:
        import ctypes

        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        PR_SET_PDEATHSIG = 1
        libc.prctl(PR_SET_PDEATHSIG, signal.SIGTERM, 0, 0, 0)
        # Ventana de carrera: si el padre murió entre el arranque y el
        # prctl, no llegará señal — detectarlo comparando el ppid.
        if os.getppid() != ppid_inicial:
            sys.exit(0)
    except (AttributeError, ImportError, OSError):
        pass


def directorio_config_usuario():
    """Carpeta de configuración por-usuario según la plataforma.

    Linux/macOS: ~/.config/sbc-inventarios (convención XDG).
    Windows: %APPDATA%\\sbc-inventarios (Roaming); si APPDATA no está
    definida cae al perfil del usuario.
    """
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "sbc-inventarios")
    return os.path.join(os.path.expanduser("~"), ".config", "sbc-inventarios")


def preparar_config_editable():
    """Solo modo binario: materializa un config.js editable y devuelve su ruta.

    El config.js va empaquetado dentro del ejecutable y ahí no se puede
    editar, así que en el primer arranque se copia junto al binario (o a
    la carpeta de config por-usuario si esa carpeta no es escribible —
    p. ej. un .exe instalado en Program Files o un .deb en /opt). Si ya
    existe una copia se respeta: es la del usuario.

    Caso borde: si junto al binario existe un config.js pero es de solo
    lectura para este usuario (p. ej. creado por root en /opt), se clona
    como semilla en la carpeta por-usuario para que pueda editarlo.
    Devuelve None si nada funcionó (en ese caso se sirve la copia interna
    del bundle) o la ruta de solo lectura como último recurso.
    """
    plantilla = os.path.join(directorio_estaticos(), NOMBRE_CONFIG)
    destinos = [
        os.path.join(directorio_programa(), NOMBRE_CONFIG),
        os.path.join(directorio_config_usuario(), NOMBRE_CONFIG),
    ]
    solo_lectura = None
    for destino in destinos:
        if os.path.exists(destino):
            if os.access(destino, os.W_OK):
                return destino
            solo_lectura = destino  # existe pero no editable: sirve de semilla
            continue
        try:
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            # Si hay una config de sistema (solo lectura), clonarla — así el
            # usuario hereda la personalización en vez de la plantilla.
            shutil.copyfile(solo_lectura or plantilla, destino)
            return destino
        except OSError:
            continue
    return solo_lectura


def parsear_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Sirve la copia local de la web del SBC y abre el navegador."
    )
    parser.add_argument(
        "puerto_posicional",
        nargs="?",
        type=int,
        metavar="puerto",
        help="puerto preferido (forma legacy; equivale a --puerto)",
    )
    parser.add_argument(
        "--puerto",
        type=int,
        default=None,
        help=f"puerto preferido (default {PUERTO_PREFERIDO}; si está ocupado se busca el siguiente libre)",
    )
    parser.add_argument(
        "--sin-navegador",
        action="store_true",
        help="no intentar abrir el navegador automáticamente",
    )
    args = parser.parse_args(argv)
    args.puerto = args.puerto if args.puerto is not None else (
        args.puerto_posicional or PUERTO_PREFERIDO
    )
    return args


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # En modo binario, /config.js se sirve desde la copia editable del
        # usuario, no desde el bundle (que es de solo lectura).
        if CONFIG_SERVIDO:
            solo_ruta = path.split("?", 1)[0].split("#", 1)[0]
            if solo_ruta.lstrip("/") == NOMBRE_CONFIG:
                return CONFIG_SERVIDO
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, formato, *args):
        pass  # consola limpia


class Servidor(socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def abrir_servidor(preferido, handler):
    """Devuelve (httpd, puerto) bindeando el primer puerto libre, o (None, None)."""
    for candidato in range(preferido, preferido + INTENTOS_PUERTO):
        try:
            return Servidor(("", candidato), handler), candidato
        except OSError:
            continue
    return None, None


def backend_configurado(ruta_config):
    """Lee el config.js servido y devuelve la primera URL activa de __SBC_API_URL__ (o None)."""
    try:
        with open(ruta_config, encoding="utf-8") as f:
            for linea in f:
                if linea.lstrip().startswith("//"):
                    continue
                m = re.search(r'__SBC_API_URL__\s*=\s*["\']([^"\']+)["\']', linea)
                if m:
                    return m.group(1).rstrip("/")
    except OSError:
        pass
    return None


def local_responde(timeout=0.5):
    """True si hay algo escuchando en localhost:8000 (backend local)."""
    try:
        with socket.create_connection(("localhost", 8000), timeout=timeout):
            return True
    except OSError:
        return False


def informar_backend(ruta_config):
    configurado = backend_configurado(ruta_config)
    local = local_responde()
    if configurado:
        print(f"Backend (config.js): {configurado}")
    else:
        print("Backend (config.js): no detectado — revisar config.js")
    if configurado and configurado == URL_BACKEND_LOCAL and not local:
        print("Aviso: config.js apunta al backend local pero no responde en "
              f"{URL_BACKEND_LOCAL} (¿falta 'uvicorn motor_sbc.api:app'?).")
    elif local and configurado and configurado != URL_BACKEND_LOCAL:
        print(f"Nota: hay un backend local respondiendo en {URL_BACKEND_LOCAL}. "
              "Para usarlo, editá config.js (hay una línea lista para descomentar).")


def abrir_navegador(url, sin_navegador):
    if sin_navegador:
        print("Navegador: omitido (--sin-navegador).")
        return
    try:
        abierto = webbrowser.open(url)
    except Exception:
        abierto = False
    if abierto:
        print(f"Navegador abierto en {url}")
    else:
        print("No se pudo abrir el navegador automáticamente "
              "(¿entorno sin escritorio?).")
        print(f"Abrí esta URL a mano: {url}")


def main(argv=None):
    global CONFIG_SERVIDO
    args = parsear_args(argv)
    ppid_inicial = os.getppid()
    armar_pdeathsig(ppid_inicial)
    estaticos = directorio_estaticos()

    if es_binario_frozen():
        CONFIG_SERVIDO = preparar_config_editable()

    handler = functools.partial(Handler, directory=estaticos)
    httpd, puerto = abrir_servidor(args.puerto, handler)
    if httpd is None:
        print(
            f"Error: ningún puerto libre entre {args.puerto} y "
            f"{args.puerto + INTENTOS_PUERTO - 1}.",
            file=sys.stderr,
        )
        return 1
    if puerto != args.puerto:
        print(f"Puerto {args.puerto} ocupado; usando {puerto}.")

    url = f"http://localhost:{puerto}"
    print(f"Dashboard SBC servido en {url}  (Ctrl+C para salir)")
    if CONFIG_SERVIDO:
        print(f"Config editable: {CONFIG_SERVIDO}")
        print("  (editala para cambiar de backend y reiniciá el programa)")
    elif es_binario_frozen():
        print("Aviso: no se pudo crear un config.js editable; se usa el interno.")
    ruta_config = CONFIG_SERVIDO or os.path.join(estaticos, NOMBRE_CONFIG)
    informar_backend(ruta_config)
    abrir_navegador(url, args.sin_navegador)

    def _sigterm(signo, frame):
        print("\nServidor detenido.")
        sys.exit(0)

    signal.signal(signal.SIGTERM, _sigterm)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
