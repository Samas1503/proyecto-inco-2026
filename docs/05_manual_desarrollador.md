# 05 – Manual de Desarrollo y Ejecución

> **Nota de actualización (2026):** la interfaz principal ya no es
> Streamlit sino el dashboard React (`web/`), desplegado en Vercel y
> servible localmente con Python puro desde `frontend/`. Las dependencias
> principales del paquete ahora incluyen `fastapi`, `uvicorn` y `psycopg`
> (historial en Postgres/Neon); `streamlit` sigue listado en
> `requirements.txt` raíz solo por compatibilidad histórica — no hay
> ninguna app que lo use. Ver §4.

## 1. Requisitos

* Python 3.9 o superior (el desarrollo y el deploy usan Python 3.12; el
  paquete declara `requires-python >=3.9`).
* `experta==1.9.4` y `frozendict==1.2` exactamente — se instalan solas como
  dependencias del paquete.
* `fastapi>=0.110`, `uvicorn>=0.29` y `psycopg[binary]>=3.2,<4` — también
  dependencias principales del paquete (API REST + historial Postgres).
* Node 20+ solo para desarrollar el dashboard React (`web/`).
* `streamlit>=1.28.0` — **legacy**: quedó en `requirements.txt` raíz pero la
  app Streamlit fue reemplazada (ver §4).

Instalación del backend (motor + CLI `sbc` + API REST):

```bash
pip install -e ./backend
```

Instalación completa del proyecto (backend editable + dependencia legacy):

```bash
pip install -r requirements.txt    # -e ./backend + streamlit (legacy, opcional)
```

Extra de API REST (equivalente a las deps principales):

```bash
pip install -e "./backend[api]"
```

No usar `frozendict>=2.x`: Experta 1.9.4 declara la dependencia exacta `frozendict==1.2` y no es compatible con la línea 2.x.

## 2. Parche de compatibilidad Python 3.10+

`experta` depende de nombres retirados de `collections` en Python 3.10+. `motor_sbc.marcos` aplica el parche antes de importar Experta. Como `backend/motor_sbc/__init__.py` importa `marcos` primero, basta con:

```python
import motor_sbc          # el parche ya quedó aplicado
# o directamente:
from motor_sbc import AgenteSBC
```

## 3. Ejecución por consola

El paquete instala el comando `sbc`. Sin argumentos abre el REPL; con flags
ejecuta una consulta one-shot:

```bash
sbc                          # REPL interactivo sbc>
sbc --caso 1                 # caso formal 1 (también 2 y 3)
sbc --texto "hace frío y vienen familias"   # consulta en lenguaje natural
sbc --hechos frio,familia    # hechos por código o alias
sbc --interactivo            # carga guiada por preguntas
sbc --caso 1 --json          # salida JSON para scripting
sbc --caso 1 --grafo c1.dot  # exporta inferencia (+ .decisiones.dot)
sbc --caso 1 --detalle       # agrega etiqueta interna y forma lógica
```

Referencia completa de flags, comandos del REPL y ejemplos:
[doc 08 – Manual del agente](08_manual_del_agente.md).

## 4. Ejecución web y API

Dashboard React (`web/` — la interfaz principal):

```bash
cd web
npm install
npm run dev          # http://localhost:5173 — vite proxifica /api → :8000
```

Copia local sin node (`frontend/` — build estático de `web/`):

```bash
python3 frontend/servir.py        # http://localhost:8080 (config.js elige backend)
./frontend/ejecutar.sh            # lanzador de escritorio (rama feat/programa-local)
./frontend/compilar-ejecutable.sh # ejecutable PyInstaller autocontenido
```

La web ofrece: chat en lenguaje natural con panel de interpretación,
historial de sesiones, base de conocimiento con **constructor interactivo
de reglas custom** (validación + simulación en vivo), analytics de uso y
certeza empírica por regla, y vista de herramientas/estado. El Streamlit
histórico (`frontend/app.py`) fue reemplazado y sobrevive en la historia
de git (`git log -- frontend/`).

API REST:

```bash
uvicorn motor_sbc.api:app --port 8000
```

Endpoints: `GET /salud`, `POST /consultar`, `POST /caso/{n}`, `GET /reglas`,
`GET /reglas/{n}`, `GET /proposiciones`, `GET /casos`, `GET /historial`,
`GET /estadisticas`, `POST /feedback`, `POST /reglas/validar`, `POST /reglas`,
`GET /reglas/custom`, `DELETE /reglas/custom/{id}`. Swagger en `/docs`;
referencia completa en [doc 13](13_api_rest.md). Las consultas se
serializan con un lock por el estado global del motor —
detalle en [doc 08](08_manual_del_agente.md#4-api-rest).

## 5. Pruebas

```bash
cd backend
python -m unittest discover -s tests -v
```

Salida esperada: **113 pruebas OK** (`test_casos`, `test_agente`,
`test_grafos`, `test_api`, `test_cli`, `test_lenguaje`, `test_analisis`).

| Archivo | Cubre |
|---|---|
| `backend/tests/test_casos.py` | Trazas y deducciones de los casos formales, cadena de la carne, anti-duplicación, cobertura R1–R30. |
| `backend/tests/test_agente.py` | Contrato de `AgenteSBC`: casos, aliases, acumulación/reinicio, serialización JSON, `explicar_regla`. |
| `backend/tests/test_grafos.py` | Tabla `REGLAS_FORMAL`, grafos de inferencia/decisiones, replay y consistencia tabla↔motor. |
| `backend/tests/test_api.py` | Endpoints de la API REST (vía `TestClient`). |
| `backend/tests/test_cli.py` | CLI one-shot (flags, `--json` puro, exportación de grafos) y REPL (replay, memoria, `porque`, EOF). |
| `backend/tests/test_lenguaje.py` | Parser NL: frases, relleno, negación, implicaciones, greedy longest-match, `cargar_texto`. |
| `backend/tests/test_analisis.py` | Validador de reglas custom: tablas de exclusión/oposición, errores, contradicciones, solapamientos, simulación del corpus (490 escenarios), veredictos, persistencia y ejecución post-cadena, endpoints REST. |

Las pruebas usan redirección de `stdout` para no depender del texto impreso
y validan la traza estructurada (`ESTADO.traza`) más la memoria simbólica
final.

## 6. Uso programático correcto

La vía recomendada es la fachada `AgenteSBC` (ver [doc 08](08_manual_del_agente.md#5-uso-como-librería-python)):

```python
from motor_sbc import AgenteSBC

agente = AgenteSBC()
agente.cargar_caso(1)
resultado = agente.consultar()      # dict serializable a JSON

print(resultado["reglas_disparadas"])   # [5, 6, 10]
print(resultado["deducidas"])           # ['N', 'O', 'P', 'X']
```

Uso directo del motor (nivel bajo, cuando se necesita la memoria de Experta):

```python
from motor_sbc.marcos import cargar_caso_1
from motor_sbc.motor_completo import MotorCompleto
from motor_sbc.explicacion import reiniciar, resumen

motor = MotorCompleto()
motor.reset()
reiniciar()

for hecho in cargar_caso_1():
    motor.declare(hecho)

motor.run(steps=500)
resumen()
```

Detalles importantes:

* `cargar_caso_N()` devuelve una lista de hechos; no la declara automáticamente.
* `reiniciar()` limpia la traza de explicación.
* `steps=500` es un tope de seguridad para detectar bucles en reglas futuras.
* `AgenteSBC` nunca imprime: la explicación se consume estructurada desde
  `resultado["traza"]`.

## 7. Notebooks históricos (Google Colab)

`docs/notebooks/` conserva los tres cuadernos del desarrollo original en Colab:

* `IC2026 - Trabajo de Campo - G2.ipynb` — cuaderno principal unificado;
* `main.ipynb` — alias del cuaderno principal;
* `Punto2_Arquitecto_Base_Hechos.ipynb` — snapshot histórico del Punto 2.

Son material de época: la fuente de verdad actual es el paquete
`backend/motor_sbc`. Si se reejecutan, subir los módulos del paquete al
entorno de Colab e instalar `experta==1.9.4` + `frozendict==1.2`.

## 8. Mantenimiento: agregar una regla

1. Agregar la proposición a `DICCIONARIO_PROPOSICIONES` en `backend/motor_sbc/marcos.py`.
2. Implementar la regla en el módulo correspondiente con nombre `rNN_descripcion`.
3. Aceptar marco y proposición cuando corresponda.
4. Agregar guarda `NOT` sobre la conclusión.
5. Definir `salience` solo si altera deliberadamente la resolución de conflictos.
6. Registrar la explicación:

```python
from motor_sbc.explicacion import registrar_explicacion
registrar_explicacion(
    31,
    premisa="...",
    conclusion="...",
    formal="...",
    deduce=("XX",),
)
```

7. Reflejar premisa/conclusiones en `REGLAS_FORMAL` de `backend/motor_sbc/grafos.py` para que el grafo la represente correctamente.
8. Agregar una prueba en `backend/tests/test_casos.py`.

## 9. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `AttributeError: module 'collections' has no attribute 'Mapping'` | Experta importada antes del parche | Importar `motor_sbc` (o `motor_sbc.marcos`) primero. |
| Conflicto de dependencias con `frozendict` | Instalada línea 2.x | `pip install frozendict==1.2 experta==1.9.4`. |
| `ModuleNotFoundError: motor_sbc` | Paquete no instalado en el entorno | `pip install -e ./backend` desde la raíz del repo. |
| `sbc: command not found` | Instalación no editable o entorno equivocado | Verificar `pip show motor-sbc`; reinstalar con `-e`. |
| `POST /consultar` devuelve 422 | Lista `hechos` vacía | Enviar al menos un código o alias. |
| `--grafo x.png` genera `.dot` en vez de PNG | Falta el binario Graphviz del sistema | `apt install graphviz` / `brew install graphviz`. |
| “AVISO: no se encontró reglas_modulos_a_b” | Motor degradado | Falta `reglas_modulos_a_b.py` en el paquete; sin él no hay motor completo. |
| Tope de 500 disparos alcanzado | Posible bucle | Revisar guardas `NOT` y conclusiones repetidas. |
| Cambios en Colab no se reflejan | Módulos cacheados | Reiniciar entorno de ejecución. |

## 10. Fallback sin Experta

`backend/motor_sbc/marcos.py` incluye clases compatibles mínimas para inspección estructural cuando Experta no está instalada. Ese fallback **no debe interpretarse como validación inferencial**. Para validar el sistema usar siempre las dependencias reales y `backend/tests/test_casos.py`.
