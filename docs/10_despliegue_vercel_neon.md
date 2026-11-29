# ☁️ Doc 10 — Despliegue: Vercel (backend + frontend) + Neon (Postgres)

Guía paso a paso para publicar el SBC en producción. El monorepo se despliega
como **dos proyectos Vercel** apuntando al mismo repositorio, más una base
**Neon** (Postgres serverless) para el historial de consultas:

```
┌──────────────────────────────────────────────────────────────────────┐
│  Repo GitHub: proyecto-inco-2026                                     │
│                                                                      │
│  Proyecto Vercel "sbc-backend"         Proyecto Vercel "sbc-frontend"│
│  root dir = backend/                   root dir = web/               │
│  api/index.py -> FastAPI               Vite build -> web/dist        │
│         │                                       │                    │
│         ▼                                       ▼                    │
│  https://sbc-backend-phi.vercel.app  <───  https://sbc-frontend-     │
│         │                                chi.vercel.app              │
│         │                       VITE_API_URL  (build time)           │
│         ▼                                                            │
│  Neon Postgres  (SBC_DATABASE_URL -> psycopg)                        │
│  historial.consultas / feedback / estadísticas / reglas_custom       │
└──────────────────────────────────────────────────────────────────────┘
```

La copia local de `frontend/` (build estático de `web/` + `servir.py` +
ejecutable PyInstaller) **no se despliega**: corre solo en local.

---

## 1. Decisiones de arquitectura

### ¿Por qué dos proyectos Vercel y no uno?

Vercel ofrece hoy **Services** (Beta): un único proyecto con `services` en
`backend/vercel.json` que convive frontend + backend en un dominio. Es la dirección
nueva de la plataforma, pero:

* está en **Beta** y el preset moderno de "app Python única" está
  *permission-gated* en algunas cuentas — en la práctica, el modelo confiable
  hoy sigue siendo **funciones por archivo en `/api`**;
* con dos proyectos cada uno tiene su propio pipeline, env vars y dominio, sin
  depender de features en beta;
* el frontend (Vite) y el backend (Python) escalan y se redeployan de forma
  independiente.

El andamiaje elegido funciona en **ambos** mundos: `backend/api/index.py` es a la vez
una función file-based y un entrypoint reconocido por el
preset FastAPI (`index.py` bajo `api/`). El routing lo resuelve Vercel:
con root dir = `backend/`, el preset FastAPI detecta `api/index.py` y
rutea todo el tráfico a la app (ese es el camino que usa el deploy real).
`backend/vercel.json` no define rewrites — solo `excludeFiles` para
achicar el bundle de la función.

### ¿Dónde vive cada pieza?

| Pieza | Archivo | Rol |
|---|---|---|
| Shim serverless | [`backend/api/index.py`](../backend/api/index.py) | Agrega `backend/` al `sys.path` y exporta `motor_sbc.api:app` como `app` (ASGI). |
| Deps de la función | [`backend/api/requirements.txt`](../backend/api/requirements.txt) | fastapi, uvicorn, experta, frozendict, psycopg — **congeladas** al espejo de `.venv`. |
| Config función | [`backend/vercel.json`](../backend/vercel.json) | `functions.excludeFiles` (`tests/`, `datos/`, `__pycache__`, `.pyc`, `.venv/`) para achicar el bundle; sin rewrites (rutea el preset FastAPI). |
| Deps canónicas | [`backend/requirements-deploy.txt`](../backend/requirements-deploy.txt) | Misma lista, junto al paquete, para reproducir el entorno del deploy. |
| Upload filter | [`backend/.vercelignore`](../backend/.vercelignore) | Excluye `tests/`, `datos/`, `.venv/` y `__pycache__` del upload (las líneas `frontend/`, `web/`, `docs/` son inofensivas: con root dir = `backend/` ya están fuera del proyecto). |
| Vars | [`.env.example`](../.env.example) | Plantilla de variables por proyecto. |

### ¿Por qué `backend/api/requirements.txt` y no el `requirements.txt` de la raíz?

Vercel **descubre el manifiesto de dependencias desde el directorio del
entrypoint hacia la raíz del proyecto**. Al existir `backend/api/requirements.txt`,
ese es el que se instala para la función — no el `requirements.txt` raíz, que
es de **desarrollo** (`-e ./backend` + `streamlit`, ~cientos de MB que
podrían acercarse al límite de 500 MB del bundle). El `.vercelignore` además
excluye el manifiesto raíz del upload para que la elección sea determinística.
Si en el futuro se prefiere un único manifiesto, la alternativa documentada es
mover estas deps al `requirements.txt` raíz — pero entonces habría que sacar
`streamlit` de ahí.

### Base de datos: Neon en vez de SQLite

`motor_sbc.historial` usa SQLite local por defecto
(`datos/historial.db`). En serverless el filesystem es **efímero y de solo
lectura fuera de `/tmp`**: el historial no persistiría (y el `mkdir` inicial
puede fallar). Por eso producción usa Postgres: si existe
`SBC_DATABASE_URL` (o `DATABASE_URL`) con una URL `postgresql://`, el mismo
`historial.py` cambia a `psycopg` y adapta el esquema automáticamente
(`INTEGER GENERATED ALWAYS AS IDENTITY`). **No hay migración que correr**: el
esquema se crea en el primer `connect`.

---

## 2. Prerequisitos

* Repo pusheado a GitHub/GitLab/Bitbucket (este andamiaje ya commiteado).
* Cuenta en [vercel.com](https://vercel.com) y en [neon.tech](https://neon.tech)
  (ambas con plan gratuito alcanzan).
* Región recomendada: **la misma para Neon y el proyecto backend**
  (p. ej. `us-east-1` / `iad1`) para minimizar latencia del historial.

Tiempo estimado total: ~10 minutos.

---

## 3. Paso A — Crear la base Neon

1. En [console.neon.tech](https://console.neon.tech) → **New project**:
   * Name: `sbc-historial`
   * Postgres version: la más reciente (16/17)
   * Region: `US East (N. Virginia)` — la misma que el backend Vercel.
2. En el dashboard del proyecto → **Connect** → copiar el connection string
   del rol `neondb_owner` (incluye password), formato:

   ```
   postgresql://<usuario>:<password>@ep-xxxx-xxxx.us-east-1.aws.neon.tech/neondb?sslmode=require
   ```

3. Opcional: crear una DB dedicada `sbc_historial` en vez de `neondb`
   (SQL editor: `CREATE DATABASE sbc_historial;`) y usarla en la URL.
4. **Guardar la URL** — va como `SBC_DATABASE_URL` en el proyecto backend.

> El esquema (`consultas`, `feedback`, índices) lo crea `historial.py` en el
> primer request: no hay migraciones manuales.

---

## 4. Paso B — Proyecto backend en Vercel

1. [vercel.com/new](https://vercel.com/new) → **Import** el repo.
2. En la pantalla de configuración:
   * **Project Name**: `sbc-backend` (el deploy real quedó en
     `https://sbc-backend-phi.vercel.app` — Vercel agrega sufijo cuando el
     nombre corto está tomado).
   * **Framework Preset**: `Other` (no hay build JS).
   * **Root Directory**: `backend` — **no la raíz del repo**: con root
     dir `backend/` Vercel detecta `api/index.py` (preset FastAPI /
     funciones file-based), instala `api/requirements.txt` y aplica
     `vercel.json` + `.vercelignore` que viven en ese directorio.
   * **Build / Output / Install Command**: dejar vacíos — la función Python
     se construye sola a partir de `api/` + `api/requirements.txt`.
3. **Environment Variables** (scope *Production*, y *Preview* si querés
   previews funcionales):

   | Variable | Valor |
   |---|---|
   | `SBC_DATABASE_URL` | `postgresql://...neon.tech/...?sslmode=require` (paso A) |

   (`DATABASE_URL` es el alias equivalente; con una de las dos alcanza. No
   definir `SBC_HISTORIAL_DB`.)
4. **Deploy**. Vercel instala `api/requirements.txt` con `uv`, compila los
   `.py` a bytecode y publica la función.
5. **Verificar** (ver §7): `curl https://sbc-backend-phi.vercel.app/salud`
   debe responder `{"estado":"ok","motor":"MotorCompleto","reglas":30,...}`
   — es la respuesta real del deploy de producción.

> Nota: Python default en Vercel es **3.12**, igual que el `.venv` del
> proyecto — no hace falta `.python-version`. Si se migrara a 3.13/3.14,
> crear ese archivo en `backend/` (el root dir del proyecto) antes de
> commitear.

---

## 5. Paso C — Proyecto frontend en Vercel

1. [vercel.com/new](https://vercel.com/new) → **Import** el **mismo repo**
   (sí, un segundo proyecto sobre el mismo repositorio).
2. Configuración:
   * **Project Name**: `sbc-frontend` (deploy real:
     `https://sbc-frontend-chi.vercel.app`).
   * **Root Directory**: `web` — ahí está `package.json` + `vite.config.ts`.
   * **Framework Preset**: se autodetecta **Vite**
     (`npm run build` → `dist`). No tocar nada.
3. **Environment Variables**:

   | Variable | Valor |
   |---|---|
   | `VITE_API_URL` | `https://sbc-backend-phi.vercel.app` (URL del paso B, sin `/` final) |

   `VITE_USE_MOCKS` dejarla en `false` o no definirla.
4. **Deploy** y abrir `https://sbc-frontend-chi.vercel.app`.

> `VITE_*` se incrusta **en build time**: si la URL del backend cambia, hay
> que redeployar el frontend (Deployments → ⋯ → Redeploy).
> CORS ya viene abierto en el backend (`allow_origins=["*"]`), no hace falta
> configuración extra.

---

## 6. Alternativa con CLIs (`vercel` + `neonctl`)

Todo lo anterior también se puede hacer por terminal (las CLIs ya están
instaladas; falta el login de cada una):

```bash
# --- Neon ---
neonctl login                                  # browser auth
neonctl projects create --name sbc-historial   # crea el proyecto
neonctl connection-string                      # imprime la URL postgres://

# --- Backend: desde backend/ (root dir del proyecto) ---
cd backend
vercel login
vercel link                                    # crear proyecto "sbc-backend"
vercel env add SBC_DATABASE_URL production     # pegar la URL de Neon
vercel --prod                                  # deploy a producción

# --- Frontend: desde web/ ---
cd ../web
vercel link                                    # crear proyecto "sbc-frontend" (otro link, otra .vercel/)
vercel env add VITE_API_URL production         # https://sbc-backend-phi.vercel.app
vercel --prod
```

Detalles:

* `vercel link` crea `.vercel/` en el directorio donde corre — por eso hay que
  linkear **dos veces**, una en `backend/` (equivale a root dir = `backend`)
  y otra en `web/` (frontend).
* `vercel env add` pregunta el valor por stdin; también sirve
  `vercel env pull` para bajarlas a un `.env` local.
* Preview deployments: `vercel` sin `--prod`.

---

## 7. Verificación post-deploy

Reemplazar `API` por la URL real del backend:

```bash
API=https://sbc-backend-phi.vercel.app   # URL real del deploy

# 1) Salud del servicio:
#    {"estado":"ok","motor":"MotorCompleto","reglas":30,"version":"1.0.0"}
curl -s $API/salud

# 2) Catálogo de casos formales
curl -s $API/casos

# 3) Consulta de inferencia (hechos formales)
curl -s -X POST $API/consultar \
  -H 'Content-Type: application/json' \
  -d '{"hechos": ["M", "W"], "incluir_grafos": false}'

# 4) Consulta en lenguaje natural
curl -s -X POST $API/consultar \
  -H 'Content-Type: application/json' \
  -d '{"texto": "hace frío y vienen familias", "incluir_grafos": false}'

# 5) Historial persistido en Neon (debe crecer tras las consultas)
curl -s "$API/historial?limite=5"
curl -s $API/estadisticas
```

Swagger UI en `https://sbc-backend-phi.vercel.app/docs` (ReDoc en `/redoc`).

Checklist del frontend: abrir `https://sbc-frontend-chi.vercel.app`, correr
una consulta desde la UI y confirmar en *Network* que las llamadas van a
`VITE_API_URL` y responden 200.

---

## 8. Limitaciones honestas del deploy

1. **Cold starts de Experta.** Cada instancia fría de la función importa
   `motor_sbc` (Experta + las 30 reglas) — el primer request tarda varios
   segundos; los siguientes sobre instancia caliente son rápidos. Además cada
   consulta instancia `AgenteSBC` nuevo (by design del motor).
2. **SQLite no persiste en serverless** — filesystem efímero y de solo
   lectura fuera de `/tmp`. Por eso `SBC_DATABASE_URL` (Neon) es
   **obligatoria** en el proyecto backend: sin ella, el historial intenta
   crear `datos/historial.db` y falla en silencio (las consultas siguen
   funcionando — `historial` nunca rompe una consulta — pero no se registra
   nada).
3. **Concurrencia.** Las consultas se serializan por instancia con un lock
   global de proceso (la traza vive en estado global de `explicacion`), y cada
   instancia serverless además es un proceso distinto: el sistema es un
   prototipo académico de baja concurrencia, no una API de alto throughput.
4. **Límites de plataforma.** Bundle ≤ 500 MB sin comprimir (por eso las deps
   slim y el `.vercelignore`); timeout de función según plan (Hobby ~60 s);
   sin websockets ni procesos de fondo — el grafo/replay llega por request,
   está bien.
5. **Secrets**: jamás commitear la `DATABASE_URL` real — va solo en las env
   vars del proyecto Vercel.

### Alternativa si el serverless de Python queda corto

Si los cold starts o el modelo funciones resultan limitantes, el mismo repo
sirve para un deploy de **proceso persistente** sin tocar código:

* **Railway / Render / Fly.io**: dos servicios (o un `Dockerfile`):
  backend `uvicorn motor_sbc.api:app --host 0.0.0.0 --port $PORT` con
  `pip install -e ./backend` + las deps de `backend/requirements-deploy.txt`;
  frontend estático con `npm run build` en `web/` servido por el CDN del
  proveedor. Warm siempre, sin cold start, y el historial igual va a Neon.
* Costo: plan mínimo pago o free-tier con sleep; a cambio desaparecen las
  limitaciones de filesystem y duración de ejecución.

---

## 9. Troubleshooting

| Síntoma | Causa probable | Fix |
|---|---|---|
| 404 en todas las rutas | El preset FastAPI no detectó `api/index.py` | Verificar que el root dir del proyecto backend sea `backend` (donde viven `api/` y `vercel.json`). |
| `ModuleNotFoundError: motor_sbc` | `motor_sbc/` no llegó al bundle | Revisar `.vercelignore`/`excludeFiles`; el shim resuelve por path, no por pip. |
| `ModuleNotFoundError: experta` | Se instaló el requirements equivocado | Confirmar que `backend/api/requirements.txt` existe (Vercel lo descubre desde `api/`). |
| `ModuleNotFoundError: psycopg` | Deps sin psycopg + `DATABASE_URL` seteada | Falta `psycopg[binary]` en `backend/api/requirements.txt`. |
| Consultas OK pero `/historial` vacío | Falta `SBC_DATABASE_URL` → SQLite efímero | Setear la env var y redeployar el backend. |
| CORS / network error en el front | `VITE_API_URL` mal seteada o con `/` final | Corregir env var y **redeployar el frontend** (build-time). |
| Deploy del front no buildea | Root dir mal puesto | Debe ser `web`, framework Vite autodetectado. |
| Timeout esporádico | Cold start de Experta | Retry; considerar Fluid compute o la alternativa Railway/Render (§8). |

---

## 10. Referencias

* [Deploy a FastAPI app on Vercel](https://vercel.com/docs/frameworks/backend/fastapi)
* [Python Functions in the /api directory](https://vercel.com/docs/functions/runtimes/python/api-directory)
* [Python runtime reference](https://vercel.com/docs/functions/runtimes/python) — entrypoints, discovery de deps, límites de bundle
* [Vercel Services (Beta)](https://vercel.com/docs/services) — alternativa monoproyecto
* [`backend/vercel.json` reference](https://vercel.com/docs/project-configuration/vercel-json)
* [Neon docs](https://neon.com/docs) y [neonctl CLI](https://neon.com/docs/reference/neon-cli)
* Docs internas: [`05_manual_desarrollador.md`](05_manual_desarrollador.md) (instalación/ejecución), [`08_manual_del_agente.md`](08_manual_del_agente.md) (API REST)
