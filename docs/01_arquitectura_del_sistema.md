# 01 – Arquitectura del Sistema Basado en Conocimiento

## 1. Propósito

El sistema asiste la operación diaria de un restaurante recomendando acciones de compra, almacenamiento, manipulación de insumos, respuesta ante crisis y ajuste de precios. El conocimiento proviene de educciones realizadas con la encargada/experta del dominio.

El sistema no calcula cantidades numéricas de inventario: infiere **decisiones cualitativas** a partir del contexto, la clientela, la operación, los proveedores y el estado de insumos.

## 2. Decisión de inferencia

Se adoptó **encadenamiento hacia adelante** porque la operatoria parte de observaciones del día:

```text
hechos observables → reglas aplicables → nuevos hechos/decisiones → nuevas reglas aplicables
```

No se parte de una hipótesis a demostrar, por lo que el encadenamiento hacia atrás no era el formalismo natural. La implementación usa **Experta 1.9.4**, un motor de producción inspirado en CLIPS con memoria de trabajo, agenda, red Rete, prioridades `salience` y condiciones `AND/OR/NOT`.

## 3. Representación híbrida

El sistema combina dos niveles:

1. **Marcos de Minsky** (`MarcoContexto`, `MarcoCliente`, `MarcoInsumo`, `MarcoProveedor`, `MarcoOperacion`), que agrupan ranuras del dominio.
2. **Proposiciones simbólicas** (`HechoSimbolico`), que representan directamente los códigos formales `A–BN`.

Las reglas aceptan ambas representaciones. Por ejemplo, R5 se activa por:

```python
Contexto(temperatura="frio")
# o
HechoSimbolico(codigo="M")
```

Esto permitió trabajar en paralelo la formalización proposicional y el modelo semántico de marcos.

## 4. Arquitectura de archivos

El backend es el paquete instalable `motor-sbc` (`backend/pyproject.toml`).
Todos los canales consumen la misma fachada, `AgenteSBC`:

```text
┌──────────────────────────────────────────────────────────────┐
│ Canales / interfaces                                         │
│  sbc                    CLI one-shot (motor_sbc.cli)         │
│  sbc>                   REPL (motor_sbc.repl)                │
│  uvicorn ... :8000      API REST (motor_sbc.api, FastAPI)    │
│  web/                   dashboard React (→ Vercel)           │
│  frontend/              copia local estática + ejecutable    │
└───────────────────────┬──────────────────────────────────────┘
                        │ cargan hechos / casos / texto, consultan
┌───────────────────────▼──────────────────────────────────────┐
│ Fachada del agente                                           │
│  backend/motor_sbc/agente.py                                 │
│  class AgenteSBC → dict JSON: iniciales, deducidas, traza,   │
│  reglas_disparadas, alertas, preguntas_sugeridas, certezas,  │
│  grafos                                                      │
└──┬──────────┬──────────┬──────────┬──────────┬────────┬──────┘
   │ texto    │ reset/   │ arma     │ sugiere  │ lee    │ post-
   │ libre    │ declare/ │ grafos   │ preguntas│ stats/ │ cadena
┌──▼───────┐  │ run      │          │          │ registra│ custom
│lenguaje. │  │          │          │          │         │
│py parser │  │          │          │          │         │
│NL        │  │          │          │          │         │
└──────────┘  │          │          │          │         │
┌─────────────▼─────┐   ┌▼──────────┐ ┌▼────────┐ ┌▼───────────────┐
│ Motor unificado   │   │ grafos.py │ │preguntas│ │ historial.py   │
│ motor_completo.py │   │ inferencia│ │.py: casi│ │ consultas,     │
│ MotorCompleto     │   │ +decisiones│ │disparo │ │ feedback,      │
│ (CDE, AB)         │   │ replay DOT│ │sobre    │ │ reglas custom  │
└───┬───────────┬───┘   └───────────┘ │REGLAS_  │ │ SQLite/Neon    │
    │           │                     │ FORMAL  │ └───────┬────────┘
┌───▼───────┐ ┌─▼───────────────┐     └─────────┘         │
│ reglas_   │ │ reglas_modulos_ │            ┌────────────▼────────┐
│ modulos_  │ │ c_d_e.py        │            │ analisis.py         │
│ a_b       │ │ R19–R30         │            │ validación estática │
│ R1–R18    │ │ stock, crisis,  │            │ + simulación de     │
│ demanda,  │ │ mermas          │            │ impacto de reglas   │
│ compras   │ │                 │            │ custom (490 escen.) │
└───┬───────┘ └───┬─────────────┘            └─────────────────────┘
    └───────┬─────┘
┌───────────▼──────────────────────────────────┐
│ marcos.py                                    │
│ diccionario A–BN, marcos, aliases,           │
│ cargadores WM0, parche collections 3.10+     │
└───────────────────────────────┬──────────────┘
                                │ instrumenta reglas
┌───────────────────────────────▼──────────────┐
│ explicacion.py                               │
│ catálogo premisa/conclusión, ESTADO.traza,   │
│ resumen, alertas R27/R28                     │
└──────────────────────────────────────────────┘

Apoyo: carga_interactiva.py (cuestionario de hechos del día → marcos +
simbólicos), consumido por --interactivo y el comando interactivo del REPL.
```

## 5. Ciclo de ejecución

`AgenteSBC` encapsula la secuencia completa; internamente:

1. El canal carga hechos: `cargar_caso(n)` usa los loaders de `marcos.py`
   (marcos + simbólicos); `cargar_hechos(...)` declara `HechoSimbolico` por
   código o alias; `cargar_marcos(...)` declara hechos ya construidos.
2. `MotorCompleto.reset()` limpia memoria y agenda.
3. `explicacion.reiniciar()` limpia la traza de explicación.
4. El agente declara los hechos con `motor.declare(...)`.
5. `motor.run(steps=500)` ejecuta el ciclo de producción:
   * equiparación;
   * formación del conjunto de conflicto;
   * resolución por prioridad/refracción;
   * disparo y aserción de conclusiones.
6. El módulo de explicación registra cada disparo en `ESTADO.traza`.
7. `consultar()` empaqueta el resultado: memoria, deducidas, traza,
   reglas disparadas, alertas, preguntas sugeridas (metarazonamiento sobre
   `REGLAS_FORMAL`), certezas empíricas por regla y los grafos de
   inferencia y decisiones. Además ejecuta la **post-cadena de reglas
   custom** (ver §8.4) y registra la consulta en el historial persistente.
8. El canal formatea la salida (consola, JSON, HTTP o componentes React).

El tope `steps=500` es una protección operativa ante bucles accidentales introducidos por reglas futuras.

## 6. Resolución de conflictos y anti-duplicación

Dos mecanismos conviven:

* `salience`: ordena reglas críticas y reproduce las trazas esperadas. R28 y R1 usan prioridad 20; R27 usa 15 y se antepone a R26 (10).
* `NOT(HechoSimbolico(codigo=<conclusión>))`: impide que una regla se reactive cuando su conclusión ya está en memoria.

La guarda es necesaria porque una misma premisa puede existir como marco y como proposición simultáneamente.

## 7. Explicabilidad

`explicacion.instrumentar(MotorCompleto)` envuelve las funciones decoradas con `@Rule` sin modificar los módulos. Cuando una regla se dispara:

1. ejecuta la acción original;
2. captura su mensaje técnico;
3. imprime/registra una explicación legible;
4. marca R27 y R28 como alertas;
5. acumula la traza para el resumen final.

La explicación es estática: el catálogo se mantiene manualmente en paralelo a las reglas.

## 8. Canales de acceso

Todos los canales consumen `AgenteSBC` y reciben el mismo resultado
estructurado (ver [doc 08 – Manual del agente](08_manual_del_agente.md)):

### CLI y REPL

`sbc` (`motor_sbc.cli`) ejecuta una consulta one-shot (`--caso`, `--hechos`,
`--interactivo`, `--json`, `--paso-a-paso`, `--grafo`, `--grafo-decisiones`,
`--detalle`) o abre el REPL `sbc>` (`motor_sbc.repl`) sin argumentos.
`--json` devuelve el resultado completo serializable, pensado para
scripting y orquestadores. `--texto` interpreta una consulta en lenguaje
natural con el parser determinista de `lenguaje.py` (ver
[doc 11](11_lenguaje_natural_y_aprendizaje.md)).

### API REST

`motor_sbc.api` expone el motor por FastAPI (`uvicorn motor_sbc.api:app`)
con endpoints de consulta (`POST /consultar`, `POST /caso/{n}`), de
conocimiento (`GET /reglas`, `/reglas/{n}`, `/proposiciones`, `/casos`),
de historial y aprendizaje (`GET /historial`, `GET /estadisticas`,
`POST /feedback`) y de reglas custom (`POST /reglas/validar`, `POST /reglas`,
`GET /reglas/custom`, `DELETE /reglas/custom/{id}`). Referencia completa:
[doc 13](13_api_rest.md). Las consultas se serializan con un lock por el
estado global de la traza.

### Dashboard web React (`web/`)

La UI principal es la app Vite + React + TypeScript de `web/`, desplegada
en Vercel ([docs/10](10_despliegue_vercel_neon.md)). Consume la API REST y
ofrece: chat con el agente en lenguaje natural (con el panel de
interpretación ✓/✗ por hecho), sesiones del historial, vista Knowledge
(diccionario de proposiciones, reglas base y **constructor interactivo de
reglas custom**), Analytics (uso y certeza empírica por regla + formulario
de feedback) y Tools (estado del backend).

### Copia local y ejecutable (`frontend/`)

`frontend/` contiene el build estático exacto de `web/` más `servir.py`
(servidor con Python puro, sin node ni pip) y `config.js` (selección del
backend en runtime). Encima se distribuyen el lanzador de escritorio
(`ejecutar.sh`, `*.desktop`) y un ejecutable PyInstaller autocontenido
(`compilar-ejecutable.sh` → GitHub Releases). Detalle:
[`frontend/README.md`](../frontend/README.md).

### Reglas custom (post-cadena)

Las reglas creadas por el usuario se validan con `analisis.py` y se
persisten en `historial.py`; en cada consulta, `AgenteSBC` las encadena
como capa booleana AND posterior al motor experta, iterando hasta punto
fijo base ↔ custom. Su semántica, validación y limitaciones se detallan en
[doc 12](12_reglas_custom_y_validacion.md).

> **Nota de actualización (2026):** la interfaz histórica de Streamlit
> (`frontend/app.py`) fue reemplazada por el dashboard React y la copia
> local de `frontend/`; sobrevive en la historia de git
> (`git log -- frontend/`). La raíz `requirements.txt` aún lista
> `streamlit` como dependencia por compatibilidad, pero ya no hay ninguna
> app Streamlit que lo consuma.

## 9. Límites arquitectónicos actuales

* No hay persistencia de inventario ni histórico de ventas.
* No hay conciliación entre comandas y stock físico.
* Las acciones deducidas son principalmente proposiciones simbólicas, no instancias completas de un marco de decisión.
* Las clases de marcos documentan ranuras pero no validan valores con `Field`.
* R26/R27 puede producir un conflicto conceptual en escenarios mixtos; ver [doc 06](06_auditoria_bucles_deadlocks.md).
