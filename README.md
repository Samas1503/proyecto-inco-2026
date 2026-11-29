# 🧠 Sistema Basado en Conocimiento: Optimización de Inventarios en Gastronomía
### Trabajo de Campo – Inteligencia del Conocimiento (InCo 2026)
**Facultad de Ingeniería – Universidad Nacional de Jujuy (FI-UNJu)**

[![Python 3.9+](https://img.shields.io/badge/python-3.9%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Experta](https://img.shields.io/badge/engine-Experta%201.9.4%20(Rete)-orange.svg)](https://github.com/nilp0inter/experta)
[![FastAPI](https://img.shields.io/badge/api-FastAPI-teal.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/dashboard-React%2018%20%2B%20Vite-61dafb.svg)](https://react.dev/)
[![Tests](https://img.shields.io/badge/tests-113%20OK-brightgreen.svg)](backend/tests/)
[![Deploy](https://img.shields.io/badge/deploy-Vercel%20%2B%20Neon-black.svg)](docs/10_despliegue_vercel_neon.md)

**Producción:** 🌐 [Dashboard](https://sbc-frontend-chi.vercel.app) · ⚙️ [API](https://sbc-backend-phi.vercel.app/salud) · 📖 [Swagger](https://sbc-backend-phi.vercel.app/docs)

---

## 👥 Grupo 02 – Integrantes
* **Carrizo, Shaira Maite** (DNI: 44326364) – `44326364@fi.unju.edu.ar`
* **Guari, Benjamin Gabriel** (DNI: 45108543) – `45108543@fi.unju.edu.ar`
* **Ortega, Franco Gabriel** (DNI: 45559826) – `45559826@fi.unju.edu.ar`
* **Paredes, Samuel Elias** (DNI: 44706400) – `44706400@fi.unju.edu.ar`
* **Pellisco, Dana Aylén** (DNI: 43698710) – `pelliscodana.12@gmail.com`
* **Perez Apumaita, Jonatan M. M.** (DNI: 44754394) – `44754394@fi.unju.edu.ar`

---

## 📌 Qué es

Un **Sistema Basado en Conocimiento (SBC)** que asiste las decisiones operativas
diarias de un restaurante — compras, menú, almacenamiento, crisis de stock,
mermas y precios — implementando las heurísticas educcionadas de la encargada
gastronómica en dos entrevistas de trabajo de campo.

En una frase: **le contás al sistema cómo viene el día (en español, por chat,
CLI o formulario) y te devuelve recomendaciones accionables con la traza
completa de qué reglas las produjeron y por qué.**

* **Motor:** Python + [Experta](https://github.com/nilp0inter/experta) (red Rete),
  encadenamiento hacia adelante, 30 reglas en 5 módulos sobre 66 proposiciones
  simbólicas `A–BN` con representación híbrida marcos de Minsky + proposiciones.
* **Interfaces:** CLI `sbc` + REPL, API REST FastAPI, dashboard React
  (desplegado en Vercel), copia local servible con Python puro y ejecutable
  de escritorio autocontenido.
* **Aprendizaje por uso:** cada consulta se persiste (SQLite local / Neon
  Postgres en producción), el usuario reporta si la recomendación funcionó y
  el sistema calcula una **certeza empírica por regla** (suavizado de Laplace).
* **Constructor de reglas:** el usuario crea reglas nuevas desde la UI; un
  validador las contrasta con la base formal (análisis estático + **simulación
  de impacto sobre 490 escenarios**) y las reglas aceptadas **se ejecutan de
  verdad** en una post-cadena de punto fijo junto al motor.

## 🏗️ Arquitectura

```mermaid
flowchart TB
    subgraph Canales["Canales de acceso"]
        CLI["CLI sbc / REPL sbc>"]
        WEB["Dashboard React<br/>(web/ → Vercel)"]
        LOC["Copia local Python<br/>(frontend/ + ejecutable)"]
        EXT["Clientes HTTP"]
    end

    subgraph Backend["backend/motor_sbc — paquete motor-sbc"]
        API["api.py<br/>FastAPI REST"]
        AG["agente.py<br/>AgenteSBC (fachada única)"]
        NL["lenguaje.py<br/>parser NL determinista"]
        MC["motor_completo.py<br/>MotorCompleto (Experta/Rete)"]
        EX["explicacion.py<br/>traza + catálogo"]
        GR["grafos.py<br/>inferencia + decisiones"]
        PR["preguntas.py<br/>cadenas casi completas"]
        AN["analisis.py<br/>validación + simulación"]
        HI["historial.py<br/>consultas, feedback, reglas custom"]
        MA["marcos.py<br/>marcos + diccionario A–BN"]
    end

    DB[("SQLite local /<br/>Neon Postgres")]

    CLI --> AG
    WEB --> API
    LOC --> API
    EXT --> API
    API --> AG
    AG --> NL
    AG --> MC
    MC --> MA
    MC --> EX
    AG --> GR
    AG --> PR
    AG --> HI
    API --> AN
    AN --> HI
    HI --> DB
```

Todos los canales consumen la misma fachada `AgenteSBC` y reciben el mismo
resultado estructurado (JSON): hechos iniciales, deducciones, traza paso a paso,
alertas, preguntas sugeridas, certezas empíricas y grafos de inferencia.

## 🚀 Quickstart

```bash
git clone https://github.com/Samas1503/proyecto-inco-2026.git
cd proyecto-inco-2026
pip install -e ./backend          # motor + CLI `sbc` (deps: experta, fastapi, uvicorn, psycopg)
```

### CLI y REPL

```bash
sbc                                                # REPL interactivo sbc>
sbc --texto "hace frío y vienen familias"          # consulta en lenguaje natural
sbc --caso 1                                       # caso formal 1 (2 y 3 también)
sbc --hechos quiebre domingo tarde carnicerias cerradas   # por código o alias
sbc --caso 3 --paso-a-paso                         # inferencia ciclo a ciclo
sbc --caso 1 --grafo c1.dot                        # exporta grafos (.dot/.png/.svg)
sbc --caso 1 --json                                # salida JSON para scripting
```

### API REST

```bash
uvicorn motor_sbc.api:app --port 8000    # Swagger en http://localhost:8000/docs

curl -X POST http://localhost:8000/consultar \
     -H 'Content-Type: application/json' \
     -d '{"texto": "me quedé sin cerveza y hay negocios cercanos abiertos"}'
```

Referencia completa de endpoints: [`docs/13_api_rest.md`](docs/13_api_rest.md).

### Dashboard React (desarrollo)

```bash
cd web && npm install && npm run dev   # http://localhost:5173 (vite proxifca /api → :8000)
```

### Copia local (sin node, sin pip)

```bash
python3 frontend/servir.py             # http://localhost:8080 — build estático de web/
```

`frontend/config.js` elige el backend (por defecto el deploy de producción;
una línea comentada apunta a `localhost:8000`).

### Ejecutable de escritorio

```bash
frontend/compilar-ejecutable.sh        # genera binario/sbc-inventarios (PyInstaller --onefile)
./frontend/binario/sbc-inventarios     # o ./frontend/ejecutar.sh con Python del sistema
./frontend/instalar-acceso-directo.sh  # acceso directo en el menú de aplicaciones
```

El tarball `binario/sbc-inventarios-linux-*.tar.gz` es el asset de los GitHub
Releases: corre sin Python ni repo, y copia su `config.js` editable al lado
del binario en el primer arranque. Detalle en [`frontend/README.md`](frontend/README.md).

### Desde Python

```python
from motor_sbc import AgenteSBC
agente = AgenteSBC()
agente.cargar_texto("es quincena, hace calor y vienen grupos grandes")
resultado = agente.consultar()     # dict JSON: deducidas, traza, grafos...
print(resultado["deducidas"])      # ['T', 'U', 'V']
```

## 📂 Estructura del monorepo

```text
├── README.md · requirements.txt · .env.example
│
├── backend/                              # motor + API (root dir del deploy backend)
│   ├── pyproject.toml                    # paquete motor-sbc, script `sbc`
│   ├── vercel.json · .vercelignore       # routing/empaque de la función serverless
│   ├── api/index.py                      # shim ASGI → motor_sbc.api:app
│   │   └── requirements.txt              # deps congeladas de la función
│   ├── requirements-deploy.txt           # copia canónica de las deps del deploy
│   ├── motor_sbc/
│   │   ├── marcos.py                     # marcos, diccionario A–BN, WM0, parche py3.10+
│   │   ├── reglas_modulos_a_b.py         # R1–R18 (demanda, compras, proveedores)
│   │   ├── reglas_modulos_c_d_e.py       # R19–R30 (stock, crisis, mermas)
│   │   ├── motor_completo.py             # MotorCompleto unificado
│   │   ├── explicacion.py                # catálogo, traza, alertas
│   │   ├── agente.py                     # AgenteSBC: fachada única + post-cadena custom
│   │   ├── lenguaje.py                   # parser NL: ~130 frases, negación, implicaciones
│   │   ├── preguntas.py                  # metarazonamiento: cadenas casi completas
│   │   ├── analisis.py                   # validación estática + simulación de impacto
│   │   ├── historial.py                  # SQLite/Postgres: consultas, feedback, reglas custom
│   │   ├── grafos.py                     # grafos inferencia/decisiones, DOT, REGLAS_FORMAL
│   │   ├── carga_interactiva.py          # cuestionario de hechos del día
│   │   ├── api.py · cli.py · repl.py     # canales
│   │   └── datos/                        # historial.db (SQLite, gitignoreado)
│   └── tests/                            # 113 tests (casos, agente, grafos, api, cli,
│                                         #   lenguaje, análisis/reglas custom)
│
├── web/                                  # dashboard React 18 + Vite + TS
│   └── src/ (Chat, Sesiones, Knowledge + ReglaBuilder, Analytics, Tools)
│
├── frontend/                             # copia local del build de web/
│   ├── servir.py · config.js             # servidor python puro + backend configurable
│   ├── ejecutar.sh · *.desktop           # lanzador de escritorio
│   └── compilar-ejecutable.sh · binario/ # ejecutable PyInstaller (GitHub Releases)
│
└── docs/
    ├── README.md · GLOSARY.md            # índice maestro + diccionario A–BN
    ├── 01..13_*.md                       # documentación técnica numerada
    ├── PRESENTACION.md                   # material de defensa del proyecto
    ├── notebooks/                        # cuadernos históricos de Colab
    ├── especificaciones/                 # guías de roles del grupo
    └── referencia/                       # fuentes de educción e informe final
```

## 🧪 Tests

```bash
cd backend
python -m unittest discover -s tests -v     # 113 tests OK (~5 s)
```

| Suite | Cubre |
|---|---|
| `test_casos.py` | Trazas y deducciones de los 3 casos formales, cadena de la carne, anti-duplicación, cobertura R1–R30. |
| `test_agente.py` | Contrato de `AgenteSBC`, aliases, acumulación/reinicio, serialización JSON. |
| `test_grafos.py` | `REGLAS_FORMAL`, grafos, replay y consistencia tabla↔motor. |
| `test_api.py` | Endpoints REST vía `TestClient`. |
| `test_cli.py` | CLI one-shot + REPL (flags, `--json`, grafos, replay, `porque`). |
| `test_lenguaje.py` | Parser NL: frases, relleno, negación, implicaciones, greedy longest-match. |
| `test_analisis.py` | Validador de reglas custom: exclusiones/oposiciones, simulación, persistencia, ejecución post-cadena, endpoints. |

## ✨ Features

| Feature | Descripción | Dónde |
|---|---|---|
| Inferencia explicable | Forward-chaining con traza paso a paso (premisa, conclusión, forma lógica) | todos los canales |
| Lenguaje natural | Scanner determinista de ~130 frases, tolerante a relleno y negaciones; interpretación transparente ✓/✗ | `--texto`, `POST /consultar`, chat web |
| Grafos de inferencia | Grafo cronológico + grafo de decisiones, replay por ciclo, export DOT/PNG | `grafos.py`, vista web |
| Preguntas del motor | Detecta reglas a UNA premisa de dispararse y sugiere qué preguntar | `preguntas.py`, `preguntas_sugeridas` |
| Aprendizaje por uso | Historial persistente + feedback + certeza empírica Laplace por regla | `historial.py`, `/estadisticas` |
| Reglas custom | Constructor visual con validación estática + simulación de impacto (490 escenarios) | vista Knowledge, `/reglas/validar` |
| Ejecución custom | Las reglas del usuario corren en post-cadena de punto fijo con las base (traza `R_C<id>`) | `agente._encadenar_reglas_custom` |
| Deploy serverless | Backend FastAPI en Vercel + Neon Postgres; frontend Vite en Vercel | [`docs/10`](docs/10_despliegue_vercel_neon.md) |
| Distribución local | Copia python puro, lanzador de escritorio y ejecutable PyInstaller autocontenido | `frontend/` |

## 📚 Documentación

Índice completo: [`docs/README.md`](docs/README.md) · Glosario y diccionario A–BN: [`docs/GLOSARY.md`](docs/GLOSARY.md) · **Material de defensa:** [`docs/PRESENTACION.md`](docs/PRESENTACION.md)

| Doc | Contenido |
|---|---|
| [`01`](docs/01_arquitectura_del_sistema.md)–[`04`](docs/04_casos_de_uso_y_trazabilidad.md) | Arquitectura, marcos, base de reglas R1–R30, casos formales |
| [`05`](docs/05_manual_desarrollador.md)–[`09`](docs/09_grafos_de_inferencia.md) | Manual de desarrollo, auditoría de bucles/deadlocks, estado final, manual del agente, grafos |
| [`10`](docs/10_despliegue_vercel_neon.md) | Despliegue Vercel + Neon paso a paso |
| [`11`](docs/11_lenguaje_natural_y_aprendizaje.md) | Parser NL, feedback/certeza empírica, preguntas del motor |
| [`12`](docs/12_reglas_custom_y_validacion.md) | Constructor de reglas, validación estática y simulación |
| [`13`](docs/13_api_rest.md) | Referencia completa de la API REST |

## ⚠️ Limitaciones honestas

Reconocidas en el informe final y en [`docs/06`](docs/06_auditoria_bucles_deadlocks.md)/[`07`](docs/07_integracion_y_estado_final.md):

1. Las reglas son **cualitativas**: recomiendan aumentar/reducir, no calculan cantidades ni porcentajes.
2. **Conflicto abierto R26/R27**: con `BC+BD+BF+BG` ambas disparan con acciones opuestas (comprar urgente vs dar de baja); hoy solo se ordenan por `salience`. El validador de reglas custom detecta este patrón.
3. R27 depende del escenario “domingo por la tarde”; requiere una tercera educción.
4. Sin stock numérico ni conciliación comandas/existencias.
5. La explicación es un catálogo estático mantenido a mano (no responde “¿por qué no X?”).
6. Las reglas custom solo admiten **AND positivas** y corren en una capa post-motor booleana (fiel a Experta para este fragmento del lenguaje; ver doc 12).
7. El parser NL cubre ~130 frases curadas del dominio (29 de las 31 proposiciones de entrada); no es un LLM.
8. Serverless tiene **cold starts** (import de Experta) y las consultas se serializan por instancia.

## 📚 Referencias

1. Blancas, Mitchell: *Sistema experto y sistema basado en conocimiento – Parte 2 (Python con Experta)*.
2. Martínez Santiago, Fernando: *Tutorial de CLIPS (I)*, Universidad de Jaén.
3. Minsky, Marvin (1974): *A Framework for Representing Knowledge*.
4. Material de la cátedra InCo 2026, FI-UNJu.
