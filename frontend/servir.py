#!/usr/bin/env python3
"""Servidor local del dashboard web del SBC — solo necesita Python 3.

    python3 servir.py [puerto]     # default 8080

Sirve la copia estática de la web React (build exacto de web/) y abre el
navegador. La URL del backend se configura en config.js (por defecto apunta
al backend desplegado en Vercel).
"""

import http.server
import os
import socketserver
import sys
import webbrowser

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, formato, *args):
        pass  # consola limpia


with socketserver.TCPServer(("", PUERTO), Handler) as httpd:
    url = f"http://localhost:{PUERTO}"
    print(f"Dashboard SBC servido en {url}  (Ctrl+C para salir)")
    webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
