"""Entrypoint serverless de Vercel para la API FastAPI del SBC.

Vercel detecta este archivo como función Python por estar dentro de `/api`
(modelo file-based) y, a la vez, `index.py` bajo `api/` es un entrypoint
reconocido por el preset de framework FastAPI: en ambos casos lo único que
necesita es una variable top-level llamada `app` que sea una aplicación ASGI.

La app real vive en ``backend/motor_sbc/api.py`` (``motor_sbc.api:app``).
Como el paquete ``motor_sbc`` no está instalado en el entorno serverless (las
deps vienen de ``backend/api/requirements.txt``, no del ``requirements.txt`` de
desarrollo que hace ``pip install -e ./backend``), se agrega ``backend/`` al
``sys.path`` antes de importar. En el deploy el repo completo está disponible
en el filesystem de la función.

Routing: ``backend/vercel.json`` reescribe ``/(.*)`` -> ``/api/index`` conservando el
path original del request, así que FastAPI resuelve sus rutas normales
(``/salud``, ``/consultar``, ``/casos``, ``/docs``, ...). Si el preset de
framework está habilitado en la cuenta, Vercel rutea todo a la app de todas
formas y el rewrite es redundante pero inofensivo.

Guía completa de despliegue: ``docs/10_despliegue_vercel_neon.md``.
"""

import sys
from pathlib import Path

# backend/ es un paquete fuente, no una instalación: resolver por path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from motor_sbc.api import app  # noqa: E402  (import tras ajustar sys.path)

__all__ = ["app"]
