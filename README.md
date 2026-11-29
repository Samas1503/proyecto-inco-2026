# 🧠 Sistema Basado en Conocimiento: Optimización de Inventarios en Gastronomía
### Trabajo de Campo – Inteligencia del Conocimiento (InCo 2026)
**Facultad de Ingeniería – Universidad Nacional de Jujuy (FI-UNJu)**

[![Python 3.9+](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Experta](https://img.shields.io/badge/engine-Experta%201.9.4%20(Rete)-orange.svg)](https://github.com/nilp0inter/experta)
[![Streamlit](https://img.shields.io/badge/frontend-Streamlit-red.svg)](https://streamlit.io/)
[![FastAPI](https://img.shields.io/badge/api-FastAPI-teal.svg)](https://fastapi.tiangolo.com/)
[![Google Colab](https://img.shields.io/badge/Colab-Open%20Notebook-yellow.svg)](https://colab.research.google.com/github/Samas1503/proyecto-inco-2026/blob/main/docs/notebooks/IC2026%20-%20Trabajo%20de%20Campo%20-%20G2.ipynb)

---

## 👥 Grupo 02 – Integrantes
* **Carrizo, Shaira Maite** (DNI: 44326364) – `44326364@fi.unju.edu.ar`
* **Guari, Benjamin Gabriel** (DNI: 45108543) – `45108543@fi.unju.edu.ar`
* **Ortega, Franco Gabriel** (DNI: 45559826) – `45559826@fi.unju.edu.ar`
* **Paredes, Samuel Elias** (DNI: 44706400) – `44706400@fi.unju.edu.ar`
* **Pellisco, Dana Aylén** (DNI: 43698710) – `pelliscodana.12@gmail.com`
* **Perez Apumaita, Jonatan M. M.** (DNI: 44754394) – `44754394@fi.unju.edu.ar`

---

## 📌 Resumen del dominio y del sistema

En un restaurante, decidir compras y stock no es solo un cálculo de entradas y salidas. Un faltante crítico interrumpe el servicio; un exceso de perecederos genera mermas. Este **Sistema Basado en Conocimiento (SBC)** implementa las heurísticas educcionadas de la encargada gastronómica para asistir decisiones operativas del día.

El sistema está implementado y verificado con:

* **encadenamiento hacia adelante** sobre el motor **Experta** (red Rete);
* representación híbrida con **marcos de Minsky** y **66 proposiciones simbólicas** `A–BN`;
* **30 reglas de producción** distribuidas en cinco módulos:
  * **A:** predicción de demanda y menú, R1–R11;
  * **B:** compras y proveedores, R12–R18;
  * **C:** almacenamiento y conservación, R19–R25;
  * **D:** crisis operativas, R26–R27;
  * **E:** mermas y ajuste de precios, R28–R30;
* **guardas `NOT`** contra disparos repetidos y prioridades (`salience`) para resolución de conflictos;
* **módulo de explicación** que registra premisa, conclusión, forma lógica y proposiciones deducidas;
* **`AgenteSBC`**, fachada única que consumen la CLI `sbc`, el REPL, la API REST y Streamlit;
* **grafos de inferencia y de decisiones** exportables a DOT/PNG con replay ciclo a ciclo.

---

## 🚀 Ejecución rápida

### Instalación (3 comandos)

```bash
git clone https://github.com/Samas1503/proyecto-inco-2026.git
cd proyecto-inco-2026
pip install -r requirements.txt        # backend editable (-e ./backend) + streamlit
```

`requirements.txt` instala el paquete `motor-sbc` en modo editable (fija `experta==1.9.4` y `frozendict==1.2`) más Streamlit. Para instalar solo el motor: `pip install -e ./backend`.

### CLI y REPL

```bash
sbc                          # REPL interactivo sbc> (sin args)
sbc --texto "hace frío y vienen familias"   # consulta en lenguaje natural
sbc --caso 1                 # caso formal 1
sbc --hechos frio,familia    # hechos por código o alias
sbc --caso 3 --json          # salida JSON para scripting
sbc --caso 1 --grafo c1.dot  # exporta inferencia + decisiones (.dot)
```

### Interfaz web Streamlit

```bash
streamlit run frontend/app.py
```

### API REST

```bash
pip install -e "./backend[api]"        # extra FastAPI/Uvicorn
uvicorn motor_sbc.api:app --port 8000  # Swagger en /docs
```

### Desde Python

```python
from motor_sbc import AgenteSBC
agente = AgenteSBC()
agente.cargar_caso(1)
resultado = agente.consultar()     # dict JSON: deducidas, traza, grafos...
```

### Pruebas automatizadas

```bash
cd backend
python -m unittest discover -s tests -v
```

La suite (42 pruebas) valida:

* Caso 1: `M,W → N,O,P,X` con orden `R5,R6,R10`;
* Caso 2: `Q,R,S → T,U,V` con orden `R7,R8,R9`;
* Caso 3: `BC,BF,BG → BH`, con la deducción adicional `C,D` por R1 porque el contexto es domingo;
* la cadena de conservación `AU → AV,AW → AX` sin deadlock;
* ausencia de disparos duplicados en los casos formales;
* cobertura mínima de activación de las 30 reglas R1–R30;
* el contrato de `AgenteSBC`, los grafos de inferencia, la API REST y la CLI/REPL.

### Google Colab

Abrir el cuaderno unificado (histórico):
👉 [`IC2026 - Trabajo de Campo - G2.ipynb`](https://colab.research.google.com/github/Samas1503/proyecto-inco-2026/blob/main/docs/notebooks/IC2026%20-%20Trabajo%20de%20Campo%20-%20G2.ipynb)

---

## 📂 Estructura del repositorio

```text
├── README.md
├── requirements.txt                          # -e ./backend + streamlit
│
├── backend/                                  # paquete instalable motor-sbc
│   ├── pyproject.toml                        # deps + extra [api] + script `sbc`
│   ├── motor_sbc/
│   │   ├── marcos.py                         # marcos, diccionario A–BN, WM0, parche
│   │   ├── reglas_modulos_a_b.py             # R1–R18 (MotorModulosAB)
│   │   ├── reglas_modulos_c_d_e.py           # R19–R30 (MotorModulosCDE)
│   │   ├── motor_completo.py                 # MotorCompleto unificado
│   │   ├── explicacion.py                    # catálogo, traza, alertas
│   │   ├── agente.py                         # AgenteSBC: fachada única
│   │   ├── grafos.py                         # grafos de inferencia/decisiones, DOT
│   │   ├── carga_interactiva.py              # cuestionario de hechos del día
│   │   ├── api.py                            # API REST FastAPI (extra [api])
│   │   ├── cli.py                            # CLI one-shot `sbc`
│   │   └── repl.py                           # REPL `sbc>` (sbc sin args)
│   └── tests/                                # test_casos, test_agente, test_grafos, test_api, test_cli
│
├── frontend/
│   ├── app.py                                # Streamlit conectado al motor real
│   └── requirements.txt
│
├── docs/notebooks/                                # cuadernos históricos de Colab
│
└── docs/
    ├── README.md                             # índice maestro de la documentación
    ├── GLOSARY.md                            # glosario + diccionario A–BN
    ├── 01..07_*.md                           # documentación técnica
    ├── 08_manual_del_agente.md               # CLI/REPL/API/librería
    ├── 09_grafos_de_inferencia.md            # grafos, replay, exportación
    ├── especificaciones/                     # guías de roles del grupo
    └── referencia/                           # fuentes de educción e informe final
```

---

## 📚 Documentación técnica

Índice completo: [`docs/README.md`](docs/README.md)

* 📖 [`docs/GLOSARY.md`](docs/GLOSARY.md): glosario y diccionario de las 66 proposiciones.
* 🏛️ [`docs/01_arquitectura_del_sistema.md`](docs/01_arquitectura_del_sistema.md): arquitectura e integración de módulos.
* 🧱 [`docs/02_modelo_de_marcos.md`](docs/02_modelo_de_marcos.md): marcos, ranuras y representación híbrida.
* 📋 [`docs/03_base_de_reglas.md`](docs/03_base_de_reglas.md): catálogo formal de R1–R30.
* 📊 [`docs/04_casos_de_uso_y_trazabilidad.md`](docs/04_casos_de_uso_y_trazabilidad.md): trazas formales y resultados reales.
* 💻 [`docs/05_manual_desarrollador.md`](docs/05_manual_desarrollador.md): instalación, ejecución y mantenimiento.
* 🛡️ [`docs/06_auditoria_bucles_deadlocks.md`](docs/06_auditoria_bucles_deadlocks.md): control de bucles, conflictos y límites.
* 🧾 [`docs/07_integracion_y_estado_final.md`](docs/07_integracion_y_estado_final.md): integración del material del Drive, reorganización, validación y limitaciones.
* 🤖 [`docs/08_manual_del_agente.md`](docs/08_manual_del_agente.md): el backend como agente: CLI `sbc`, REPL, API REST y librería.
* 🕸️ [`docs/09_grafos_de_inferencia.md`](docs/09_grafos_de_inferencia.md): grafos de inferencia/decisiones, replay y exportación DOT/PNG.

---

## ⚠️ Limitaciones conocidas del conocimiento actual

El informe final reconoce explícitamente estas limitaciones; no son errores de instalación ni de ejecución:

1. Las reglas son cualitativas: recomiendan aumentar/reducir, pero no calculan cantidades ni porcentajes.
2. Si coexisten negocios cercanos abiertos y carnicerías cerradas, **R26 y R27 pueden dispararse juntas** con recomendaciones opuestas; actualmente solo se ordenan por prioridad.
3. R27 está muy ligada al caso “domingo por la tarde” y requiere una tercera educción para generalizarse.
4. El sistema no mantiene stock numérico ni concilia comandas con existencias reales.
5. La explicación es estática: usa un catálogo mantenido manualmente y no responde preguntas contrafactuales del tipo “¿por qué no?”.
6. Las clases de marcos no validan todavía tipos ni valores de ranuras; la validación opera sobre los valores cargados por las interfaces.

---

## 📚 Referencias

1. Blancas, Mitchell: *Sistema experto y sistema basado en conocimiento – Parte 2 (Python con Experta)*.
2. Martínez Santiago, Fernando: *Tutorial de CLIPS (I)*, Universidad de Jaén.
3. Minsky, Marvin (1974): *A Framework for Representing Knowledge*.
4. Material de la cátedra InCo 2026, FI-UNJu.

---

## ☁️ Despliegue

El monorepo se publica como **dos proyectos Vercel** sobre este mismo repo
más una base **Neon** (Postgres serverless):

* **Backend** (`sbc-api`): FastAPI en [`backend/api/index.py`](api/index.py) como
  función serverless, dependencias congeladas en `backend/api/requirements.txt` y
  routing en [`backend/vercel.json`](backend/vercel.json). El historial persiste en Neon vía
  `SBC_DATABASE_URL` — el filesystem serverless no conserva el SQLite local.
* **Frontend** (`sbc-web`): app Vite + React en `web/` con `VITE_API_URL`
  apuntando al backend. El Streamlit legacy de `frontend/` queda solo para
  desarrollo local.

Guía paso a paso (dashboard y CLI, verificación con `curl`, limitaciones y
troubleshooting): [`docs/10_despliegue_vercel_neon.md`](docs/10_despliegue_vercel_neon.md).
