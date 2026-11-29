#!/usr/bin/env python3
"""Programa local del dashboard web del SBC — solo necesita Python 3.

    python3 servir.py [puerto]        # default 8080 (busca uno libre si está ocupado)
    python3 servir.py --puerto 9000 --sin-navegador
    ./ejecutar.sh                     # lanzador de escritorio (recomendado)

Sirve la copia estática de la web React (build exacto de web/), abre el
navegador por defecto y muestra el estado del backend configurado en
config.js (por defecto apunta al deploy en Vercel). Ctrl+C lo detiene.
"""

import argparse
import http.server
import os
import re
import signal
import socket
import socketserver
import sys
import webbrowser

PUERTO_PREFERIDO = 8080
INTENTOS_PUERTO = 50  # si el preferido está ocupado, prueba los siguientes
URL_BACKEND_LOCAL = "http://localhost:8000"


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
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, formato, *args):
        pass  # consola limpia


class Servidor(socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def abrir_servidor(preferido):
    """Devuelve (httpd, puerto) bindeando el primer puerto libre, o (None, None)."""
    for candidato in range(preferido, preferido + INTENTOS_PUERTO):
        try:
            return Servidor(("", candidato), Handler), candidato
        except OSError:
            continue
    return None, None


def backend_configurado():
    """Lee config.js y devuelve la primera URL activa de __SBC_API_URL__ (o None)."""
    try:
        with open("config.js", encoding="utf-8") as f:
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


def informar_backend():
    configurado = backend_configurado()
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
    args = parsear_args(argv)
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    httpd, puerto = abrir_servidor(args.puerto)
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
    informar_backend()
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
