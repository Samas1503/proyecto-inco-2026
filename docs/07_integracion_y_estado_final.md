# 07 – Integración del material del Drive y estado final

## 1. Fuentes incorporadas

La sincronización incorporó al repositorio los materiales finales compartidos en Google Drive:

### Implementación

* `reglas_modulos_a_b.py` – módulo nuevo con R1–R18.
* `motor_completo.py` – motor unificado e instrumentado.
* `explicacion.py` – catálogo de explicaciones y traza.
* `interfaz.py` – interfaz de consola.
* cuaderno principal actualizado de 19 celdas.

### Documentos

* informe final en Word y extracción textual;
* análisis de educción/análisis de tarea en Word y extracción textual.

Los archivos `marcos.py` y `reglas_modulos_c_d_e.py` del Drive eran idénticos a los que ya estaban en el repositorio.

### Reorganización del repositorio (hito posterior)

La etapa posterior empaquetó el backend y reorganizó el repo:

* `implementacion/` → `backend/motor_sbc/` como paquete instalable
  `motor-sbc` (`backend/pyproject.toml`, `pip install -e ./backend`).
* Nueva fachada `AgenteSBC` (`agente.py`): todos los canales consumen el
  mismo resultado estructurado JSON-serializable.
* Nuevos canales: CLI one-shot `sbc` (`cli.py`), REPL `sbc>` (`repl.py`) y
  API REST (`motor_sbc.api`, extra `pip install -e "./backend[api]"`), que
  reemplazan a la consola original del informe (`interfaz.py`); el
  cuestionario de hechos vive en `carga_interactiva.py`.
* Nuevo módulo `grafos.py`: grafos de inferencia y de decisiones, replay
  por ciclo y exportación DOT (ver [doc 09](09_grafos_de_inferencia.md)).
* `test_casos.py` → `backend/tests/`, junto con `test_agente.py`,
  `test_grafos.py`, `test_api.py` y `test_cli.py`.
* `specs/` → `docs/especificaciones/`, `documentos_referencia/` →
  `docs/referencia/`, `GLOSARY.md` → `docs/GLOSARY.md`, cuadernos →
  `docs/notebooks/`.

### Evolución posterior (hitos siguientes)

Después de la reorganización en paquete, el sistema siguió creciendo (en
orden cronológico de incorporación):

* **Consultas en lenguaje natural** (`lenguaje.py`): parser determinista de
  ~130 frases del dominio con tolerancia a relleno, detección de negación
  e implicaciones triviales; disponible en `--texto`, la API y el chat web
  (ver [doc 11](11_lenguaje_natural_y_aprendizaje.md)).
* **Ciclo de mejora de la base de conocimiento**: historial persistente de
  consultas (`historial.py`, SQLite local / Neon Postgres), feedback del
  usuario, certeza empírica por regla con suavizado de Laplace y
  **preguntas del motor** (metarazonamiento sobre cadenas casi completas,
  `preguntas.py`).
* **Dashboard web React** (`web/`): reemplazó al frontend Streamlit
  (legacy, en historia de git); vistas Chat, Sesiones, Knowledge,
  Analytics y Tools.
* **Despliegue serverless**: backend FastAPI en Vercel (`backend/api/`),
  Neon Postgres para el historial y frontend Vite en Vercel
  (ver [doc 10](10_despliegue_vercel_neon.md)).
* **Distribución local**: `frontend/` pasó a ser la copia estática del
  build de `web/` servible con Python puro (`servir.py` + `config.js`),
  con lanzador de escritorio y ejecutable PyInstaller autocontenido
  distribuido como asset de GitHub Releases.
* **Constructor interactivo de reglas** (`analisis.py` + `ReglaBuilder` en
  web): el usuario crea reglas custom (AND positivas) con validación
  estática (exclusiones mutuas, oposiciones, ciclos, redundancia) y
  simulación de impacto sobre 490 escenarios; las reglas aceptadas se
  ejecutan en una post-cadena de punto fijo junto al motor
  (ver [doc 12](12_reglas_custom_y_validacion.md)).

## 2. Cambio de estado respecto de la versión anterior

Antes de la sincronización:

* no existía `reglas_modulos_a_b.py`;
* no existía motor unificado;
* el frontend simulaba decisiones con condicionales;
* no existía suite de validación ejecutable;
* la documentación describía el sistema objetivo más que el sistema integrado.

Estado actual:

* R1–R30 están implementadas;
* `MotorCompleto` integra los módulos por herencia múltiple;
* el módulo de explicación registra trazas estructuradas;
* `AgenteSBC` es la capa única de consulta: CLI `sbc`, REPL, API REST y el
  dashboard web ejecutan el motor real;
* `backend/tests/` valida reproduciblemente los casos formales, el agente,
  los grafos, la API, la CLI/REPL, el parser de lenguaje natural y el
  análisis/ejecución de reglas custom — **113 pruebas**;
* la documentación refleja el comportamiento real, incluidas las deducciones adicionales del Caso 3.

## 3. Resultados de validación

Comando:

```bash
cd backend
python -m unittest discover -s tests -v
```

Resultado: **113 pruebas OK** (los 6 tests originales de casos más la
cobertura de agente, grafos, API, CLI/REPL, lenguaje natural y análisis de
reglas custom).

| Caso/prueba | Resultado |
|---|---|
| Caso 1 | `R5,R6,R10`; deduce `N,O,P,X` |
| Caso 2 | `R7,R8,R9`; deduce `T,U,V` |
| Caso 3 | `R1,R27`; deduce `C,D,BH`; no dispara R26 |
| Cadena carne | `R22,R23`; deduce `AV,AW,AX` |
| Duplicación | no hay reglas repetidas en la traza |

## 4. Observaciones del informe final

El informe final considera el prototipo completo y ejecutable. Destaca:

* la correspondencia 1 a 1 entre formalización y reglas;
* la utilidad del módulo de explicación para transparencia;
* la representación híbrida como soporte de trazabilidad y trabajo paralelo;
* la correcta reproducción de los tres casos de uso.

También documenta que en el Caso 3 se dispara R1 además de R27 porque el cargador declara domingo. Este comportamiento es coherente con la base de conocimiento y no es una contradicción.

## 5. Limitaciones reconocidas

1. Reglas cualitativas: no calculan `+40%`, `-50%` ni precios exactos.
2. Conflicto abierto R26/R27 en escenarios mixtos.
3. R27 depende de una situación muy específica (“domingo por la tarde”).
4. No hay stock numérico ni conciliación ventas/inventario.
5. La base fue construida con una única experta y requiere validación adicional.
6. La explicación es estática y no interactiva.
7. La interfaz de consola no es ideal para personal operativo; el dashboard web mejora la presentación, pero sigue siendo un prototipo.

## 6. Trabajo futuro recomendado

* Incorporar inventario numérico mínimo: stock actual, stock mínimo, mermas y ventas.
* Conciliar comandas con existencias.
* Resolver explícitamente el conflicto R26/R27 con validación de la experta.
* Realizar la tercera educción sobre carne en mal estado, vencimientos, apagones y menús mal recibidos.
* Validar valores de ranuras con `Field` o una capa de normalización.
* Introducir un marco/estructura de decisión para acciones, no solo proposiciones.
* Reemplazar la explicación estática por trazas con referencias a los hechos específicos que activaron cada regla.

## 7. Criterio de verdad para futuras modificaciones

Si una fuente histórica difiere del comportamiento implementado, priorizar en este orden:

1. pruebas ejecutables `backend/tests/`;
2. informe final y documentación `docs/` actualizada;
3. notebooks reejecutados;
4. archivos históricos de `docs/referencia/`.
