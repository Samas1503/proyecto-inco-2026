# 08 – Manual del Agente: el backend como herramienta de consola, API y librería

`AgenteSBC` (`backend/motor_sbc/agente.py`) es la capa única de consulta del
motor de inferencia. Todos los canales del sistema la consumen: la CLI
one-shot `sbc`, el REPL interactivo `sbc>`, la API REST y (a través de la
API) el dashboard web React y la copia local. Esto permite usar el backend
como **agente**: se le entregan hechos, un caso formal o texto en lenguaje
natural, y devuelve siempre el mismo resultado estructurado, serializable
a JSON.

```text
sbc (CLI one-shot) ─┐
sbc> (REPL)         ┤
API REST ──► dashboard web React / copia local / clientes HTTP
                    │
                    ▼
código Python ──► AgenteSBC ──► MotorCompleto (Experta) + traza + grafos
                                   + preguntas + certezas + reglas custom
```

El agente nunca imprime por `stdout`: la explicación se consume estructurada
desde la traza, y cada canal la formatea por su cuenta.

---

## 1. Instalación

Requisito: **Python 3.9 o superior**. Las dependencias del motor
(`experta==1.9.4`, `frozendict==1.2`) se instalan solas al instalar el paquete.

```bash
# Solo el motor (incluye la CLI `sbc` y el REPL)
pip install -e ./backend

# Todo el proyecto: backend editable + Streamlit
pip install -r requirements.txt

# Motor + API REST (FastAPI/Uvicorn)
pip install -e "./backend[api]"
```

`pip install -e ./backend` instala el paquete `motor-sbc` en modo editable y
registra el comando `sbc` en el entorno.

> **Graphviz (opcional):** exportar grafos a `.dot` no requiere nada extra.
> Para exportar a PNG/SVG hace falta el binario `dot` del sistema
> (`apt install graphviz`, `brew install graphviz`). Sin él, `--grafo`
> exporta igualmente el `.dot`.

---

## 1.5 Consultas en lenguaje natural

Los canales de consulta libre (CLI `--texto`, `POST /consultar`, el chat del
dashboard web) aceptan texto libre en español además de códigos formales.
El módulo `motor_sbc/lenguaje.py` interpreta la consulta con un scanner
determinista de frases del dominio (greedy longest-match global, tolerancia
a palabras de relleno, detección de negación con ventana de 3 palabras y
expansión de implicaciones triviales como "domingo por la tarde" → domingo).
**No es un modelo de lenguaje**: la interpretación es transparente y siempre
se informa qué hechos se reconocieron (y cuáles se descartaron por negación)
para que el usuario pueda reformular. Detalle completo:
[doc 11](11_lenguaje_natural_y_aprendizaje.md).

```bash
# CLI
sbc --texto "hace frío y vienen familias con niños"
sbc --texto "es domingo por la tarde, no tengo carne y las carnicerías están cerradas"

# API REST
curl -X POST http://localhost:8000/consultar \
     -H 'Content-Type: application/json' \
     -d '{"texto": "me quedé sin cerveza y hay negocios cercanos abiertos"}'
```

```python
# Librería
agente = AgenteSBC()
parseo = agente.cargar_texto("es quincena, hace calor y vienen grupos grandes")
print(parseo["codigos"])       # ['Q', 'R', 'S']
resultado = agente.consultar() # incluye resultado["parseo"] con la interpretación
```

En el dashboard, el chat es el modo principal de consulta y cada respuesta
muestra el panel "Interpretación de la consulta" con los hechos reconocidos
(✓) y los negados (✗). En la API, `texto` y `hechos` son mutuamente
excluyentes (422 si se mandan ambos o ninguno).

## 2. CLI one-shot: `sbc`

Ejecuta una consulta y termina. Sin argumentos (o sin fuente de hechos),
abre el REPL (sección 3). También se puede invocar como
`python -m motor_sbc.cli`.

```bash
sbc                               # sin args → REPL interactivo sbc>
sbc --caso 1                      # ejecuta un caso formal (1, 2 o 3)
sbc --hechos M,W                  # hechos por código, separados por coma
sbc --hechos frio familia         # también separados por espacio, con alias
sbc --hechos fin de semana        # alias multi-palabra sin comillas (greedy)
sbc --interactivo                 # carga guiada por preguntas (hechos del día)
sbc --caso 3 --json               # salida JSON puro (scripting/orquestadores)
sbc --caso 1 --paso-a-paso        # muestra la inferencia ciclo a ciclo
sbc --caso 1 --grafo c1.dot       # exporta inferencia + decisiones (.dot)
sbc --caso 1 --grafo c1.png       # PNG (requiere binario graphviz del sistema)
sbc --caso 1 --detalle            # agrega forma lógica y etiqueta interna
```

| Flag | Efecto |
|---|---|
| `--caso N` | Carga el caso formal N (1, 2 o 3) con su memoria inicial completa (marcos + proposiciones). |
| `--hechos X` | Declara proposiciones iniciales por código (`M`, `bc`) o alias (`frio`, `familia`, `quiebre`). Acepta comas, punto y coma o espacios como separadores y agrupa alias multi-palabra automáticamente (`fin de semana`, `grupos grandes`). Repetible. |
| `--interactivo` | Lanza el cuestionario de hechos del día (contexto, clientes, operación, proveedores, insumos). |
| `--json` | Imprime únicamente el JSON del resultado de `AgenteSBC.consultar()` por stdout (avisos van a stderr). Es lo que habilita usar el backend como agente desde scripts u orquestadores. |
| `--paso-a-paso` | Encabeza cada paso de la traza con `Ciclo k — regla Rn`. |
| `--grafo RUTA` | Exporta el grafo de inferencia a `.dot`, `.png` o `.svg` según la extensión, y el de decisiones a `RUTA` con sufijo `.decisiones` (`c1.dot` → `c1.decisiones.dot`). PNG/SVG requieren el binario `dot` de Graphviz; si no está, se exporta el `.dot` y se avisa. |
| `--grafo-decisiones RUTA` | Exporta solo el grafo de decisiones a otra ruta. |
| `--detalle` | La referencia de cada regla incluye la etiqueta interna (`R_E / R5`) y la forma lógica (`M → N`). |

`--caso`, `--hechos` e `--interactivo` son mutuamente excluyentes. Las
entradas no reconocidas no cortan la consulta: quedan informadas en
`no_reconocidos` del resultado y con un aviso `[AVISO]`.

### Ejemplo de salida real (`sbc --caso 1`)

```text
======================================================================
 Caso 1: clima frío y público familiar
======================================================================

Hechos iniciales:
  - M: Temperatura es frío
  - W: Tipo de cliente es Familia

Encadenamiento hacia adelante:
 -> Sugerencia: Ofrecer menú caliente (sopas) (N)
      porque la temperatura es fría (M) (Regla R5)
 -> Sugerencia: Mantener el menú habitual y ofrecer sándwiches y pizzas (O, P)
      porque la temperatura es fría (M) (Regla R6)
 -> Sugerencia: Los comensales prefieren menú al plato (X)
      porque el tipo de cliente es Familia (W) (Regla R10)

======================================================================
 RESUMEN DE DECISIONES DEL SISTEMA
======================================================================
  1. [R5        ]        Ofrecer menú caliente (sopas) (N)
  2. [R6        ]        Mantener el menú habitual y ofrecer sándwiches y pizzas (O, P)
  3. [R10       ]        Los comensales prefieren menú al plato (X)

 Proposiciones deducidas: N, O, P, X
 Reglas disparadas: 3
```

### Ejemplo con `--json` (salida real)

```bash
$ sbc --hechos frio,familia --json | python -m json.tool | head -30
```

```json
{
 "iniciales": ["M", "W"],
 "no_reconocidos": [],
 "memoria": ["M", "W", "N", "O", "P", "X"],
 "deducidas": ["N", "O", "P", "X"],
 "traza": [
  {
   "regla": 5,
   "etiqueta": "R_E / R5",
   "conclusion": "Ofrecer menú caliente (sopas) (N)",
   "premisa": "la temperatura es fría (M)",
   "formal": "M → N",
   "tipo": "sugerencia",
   "deduce": ["N"]
  },
  { "regla": 6, "etiqueta": "R_F / R6", "...": "..." },
  { "regla": 10, "etiqueta": "R_J / R10", "...": "..." }
 ],
 "reglas_disparadas": [5, 6, 10],
 "alertas": [],
 "disparos": 3,
 "tope_alcanzado": false,
 "grafos": { "inferencia": "...", "decisiones": "..." }
}
```

El JSON es puro: se puede encadenar con `jq`, consumir desde otro proceso o
guardarlo como artefacto de una corrida.

---

## 3. REPL: `sbc>`

`sbc` sin argumentos abre una sesión interactiva con estado (también
`python -m motor_sbc.repl`). Un solo `AgenteSBC` por sesión: los comandos
`hechos` e `interactivo` **acumulan** hechos; `caso` reinicia la memoria y
carga el caso completo; `consultar` ejecuta el motor sobre lo acumulado.
Los comandos no distinguen mayúsculas ni tildes.

| Comando | Efecto |
|---|---|
| `caso N` | Reinicia la memoria y carga el caso formal N (1–3): marcos + simbólicos. |
| `hechos X Y …` | Agrega proposiciones por código o alias (acumulativo; también separadas por coma: `hechos M,W frio`). Alias multi-palabra sin comillas. |
| `interactivo` | Cuestionario guiado de hechos del día (marcos + simbólicos derivados). |
| `consultar` | Ejecuta `AgenteSBC.consultar()` y muestra hechos, traza y resumen. Aliases: `consulta`, `correr`, `run`. |
| `paso` | Replay: muestra el siguiente ciclo de la última consulta con detalle (`Regla R_AA / R27: BC ∧ BF ∧ BG → BH`); al final avisa `fin de la inferencia`. |
| `grafo [ruta]` | Sin ruta: imprime el DOT de ambos grafos. Con ruta: exporta inferencia a `ruta` y decisiones a `ruta.decisiones.*` (DOT; PNG/SVG con graphviz). Alias: `grafos`. |
| `decisiones` | Imprime la cadena causal de cada acción deducida (justificación hacia atrás, texto). |
| `memoria` | Lista las proposiciones en memoria marcando `[inicial]`/`[deducida]`, más las entradas no reconocidas pendientes. |
| `porque RN` | Explicación estática de la regla (forma lógica, premisa, conclusión, deduce). Acepta `porque R5` o `porque 27`. |
| `limpiar` | Reinicia el agente (memoria y traza vacías). Aliases: `reiniciar`, `reset`. |
| `ayuda` | Lista de comandos. Aliases: `help`, `?`. |
| `salir` | Cierra el REPL (también `exit`, `quit`, Ctrl+D; Ctrl+C no tira la sesión). |

### Sesión de ejemplo (salida real)

```text
$ sbc
======================================================================
 SBC — Sistema Basado en Conocimiento de inventarios (InCo 2026)
======================================================================
 Escribí 'ayuda' para ver los comandos y 'salir' para terminar.
sbc> hechos quiebre domingo tarde carnicerias cerradas
Cargadas: BC, BF, BG
sbc> consultar

Hechos iniciales:
  - BC: Momento es Crítico y Falta Insumo
  - BF: Día es Domingo por la tarde
  - BG: Carnicerías están cerradas

Encadenamiento hacia adelante:
 !! ALERTA: Dar de baja el producto y ofrecer una alternativa (BH)
      porque hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG) (Regla R27)

======================================================================
 RESUMEN DE DECISIONES DEL SISTEMA
======================================================================
  1. [R27       ] ALERTA Dar de baja el producto y ofrecer una alternativa (BH)

 Proposiciones deducidas: BH
 Reglas disparadas: 1
sbc> porque R27

Regla R27 — tipo: alerta
  Forma lógica: BC ∧ BF ∧ BG → BH
  Premisa:      hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG)
  Conclusión:   Dar de baja el producto y ofrecer una alternativa (BH)
  Deduce:       BH
sbc> memoria

Proposiciones en memoria (4):
  BC  Momento es Crítico y Falta Insumo  [inicial]
  BF  Día es Domingo por la tarde  [inicial]
  BG  Carnicerías están cerradas  [inicial]
  BH  Dar de baja producto y ofrecer alternativa  [deducida]
sbc> salir
Hasta luego.
```

> **Nota:** cargar solo simbólicos (`hechos`) declara `HechoSimbolico`, no
> marcos. Por eso en la sesión anterior se dispara únicamente R27 y no R1:
> la premisa `A ∨ B` de R1 necesita el simbólico `A`/`B` o el marco
> `MarcoContexto(dia=...)`. `domingo tarde` resuelve a `BF` (horario crítico),
> no a `B` (día domingo). Para reproducir el Caso 3 completo —que además
> dispara R1 porque el cargador declara `MarcoContexto(dia="domingo")`— usar
> `caso 3`, `interactivo` o `hechos BC BF BG domingo` (alias de `B`).

---

## 4. API REST

El paquete expone el motor por HTTP con FastAPI. Requiere el extra `api`.

```bash
pip install -e "./backend[api]"
uvicorn motor_sbc.api:app --port 8000
# o equivalente:
python -m motor_sbc.api        # uvicorn embebido en :8000
```

Documentación interactiva generada: Swagger en `http://localhost:8000/docs`
y ReDoc en `/redoc`. CORS es permisivo (prototipo académico).

### Endpoints

| Método y ruta | Descripción | Respuesta |
|---|---|---|
| `GET /salud` | Estado del servicio. | `{"estado": "ok", "motor": "MotorCompleto", "reglas": 30, "version": "1.0.0"}` |
| `POST /consultar` | Ejecuta el motor con hechos iniciales o `texto` en lenguaje natural. | Resultado completo de `AgenteSBC.consultar()` (422 si se mandan ambos o ninguno). |
| `POST /caso/{n}` | Ejecuta el caso formal `n` (1–3). | Resultado completo (404 si el caso no existe). |
| `GET /reglas` | Catálogo completo R1–R30. | Lista de `{numero, premisa, conclusion, formal, tipo, deduce}`. |
| `GET /reglas/{n}` | Justificación estática de la regla `n`. | Objeto regla (404 si no existe). |
| `GET /proposiciones` | Diccionario canónico A–BN. | `{codigo: {desc, categoria, ranura, valor}}`. |
| `GET /casos` | Metadata de los tres casos formales. | Lista de `{numero, titulo, iniciales, esperadas, nota}`. |
| `GET /historial?limite=N` | Consultas recientes persistidas (default 20, tope 100). | `{"consultas": [{id, ts, fuente, texto, iniciales, reglas}]}` |
| `GET /estadisticas` | Uso y éxito empírico por regla + total de consultas. | `{"reglas": {"n": {disparos, aplicadas, exitos, fracasos, certeza}}, "total_consultas"}` |
| `POST /feedback` | Registra resultado real de una recomendación (201). | `{"estado": "ok", "regla": n}` (422 si `regla` fuera de 1..30). |
| `POST /reglas/validar` | Analiza una regla custom candidata sin persistirla. | Contrato completo del validador (ver [doc 12](12_reglas_custom_y_validacion.md)). |
| `POST /reglas` | Valida y persiste una regla custom (201). | `{"id": n, "validacion": {...}}` (422 si hay errores duros). |
| `GET /reglas/custom` | Lista las reglas custom (activas e inactivas). | `{"reglas": [{id, antecedentes, consecuentes, descripcion, salience, ts, activa}]}` |
| `DELETE /reglas/custom/{id}` | Desactiva una regla custom (borrado lógico). | `{"estado": "ok"}` (404 si no existe o ya está inactiva). |

Referencia endpoint por endpoint con ejemplos curl reales:
[doc 13 – API REST](13_api_rest.md).

### `POST /consultar`

Cuerpo:

```json
{ "hechos": ["frio", "familia"], "incluir_grafos": true }
```

* `hechos` (requerido salvo `texto`): códigos formales o aliases. Los no
  reconocidos se devuelven en `no_reconocidos` sin cortar la consulta.
* `texto` (requerido salvo `hechos`): consulta en lenguaje natural; el
  resultado agrega la clave `parseo` con la interpretación transparente.
  `texto` y `hechos` son mutuamente excluyentes (422).
* `incluir_grafos` (opcional, por defecto `true`): si es `false`, el
  resultado no trae la clave `grafos` (respuestas más livianas).

Ejemplo real:

```bash
$ curl -s -X POST http://localhost:8000/consultar \
    -H "Content-Type: application/json" \
    -d '{"hechos": ["frio", "familia"], "incluir_grafos": false}'
```

```json
{
 "iniciales": ["M", "W"],
 "deducidas": ["N", "O", "P", "X"],
 "reglas_disparadas": [5, 6, 10],
 "alertas": [],
 "disparos": 3,
 "tope_alcanzado": false,
 "memoria": ["M", "W", "N", "O", "P", "X"],
 "no_reconocidos": [],
 "traza": ["…pasos con premisa/conclusion/formal/tipo/deduce…"],
 "preguntas_sugeridas": [],
 "certezas": {"5": {"disparos": 3, "aplicadas": 0, "exitos": 0, "fracasos": 0, "certeza": null}},
 "consulta_id": 12
}
```

### Concurrencia: consultas serializadas

La traza de cada consulta se acumula en un estado global de proceso
(`motor_sbc.explicacion.ESTADO`), compartido por todos los agentes. Para que
dos requests en paralelo no entremezclen trazas ni grafos, la API ejecuta
toda la secuencia *crear agente → cargar hechos → consultar* bajo un lock
global (`_CONSULTA_LOCK`): **las consultas se serializan**. Es una decisión
aceptable para el prototipo; si se escala a producción hay que aislar el
estado por consulta.

---

## 5. Uso como librería Python

```python
from motor_sbc import AgenteSBC

agente = AgenteSBC()                  # incluir_grafos=True por defecto
agente.cargar_caso(1)                 # o cargar_hechos(["M", "W"])
resultado = agente.consultar()        # dict serializable a JSON

print(resultado["deducidas"])         # ['N', 'O', 'P', 'X']
print(resultado["reglas_disparadas"]) # [5, 6, 10]
agente.reiniciar()                    # memoria y traza en cero
```

### Métodos de instancia

| Método | Descripción |
|---|---|
| `cargar_caso(n)` | Carga el caso formal `n` (1–3): marcos + simbólicos. Devuelve los códigos iniciales. |
| `cargar_hechos(entradas)` | Declara `HechoSimbolico` por código o alias, acumulativo. Devuelve los códigos cargados; los no reconocidos quedan en `agente.no_reconocidos`. |
| `cargar_texto(texto)` | Interpreta texto libre con el parser NL y carga los hechos reconocidos. Devuelve el dict de parseo (`codigos`, `reconocidos`, `negados`) — ver [doc 11](11_lenguaje_natural_y_aprendizaje.md). |
| `cargar_marcos(hechos)` | Declara hechos ya construidos (marcos y/o `HechoSimbolico`). |
| `consultar(steps=500)` | Ejecuta el encadenamiento y devuelve el dict resultado. `steps` es el tope anti-bucles. |
| `reiniciar()` | Deja el agente como recién creado (motor, memoria, traza e iniciales en cero). |
| `proposiciones_en_memoria()` | Códigos simbólicos presentes en la memoria de trabajo, en orden. |

### Métodos estáticos (sin ejecutar el motor)

| Método | Descripción |
|---|---|
| `AgenteSBC.explicar_regla(n)` | Justificación del catálogo de la regla `n`: `{numero, premisa, conclusion, formal, tipo, deduce}` (`deduce` es tupla), o `None` si no existe. Acepta `5`, `"5"` o `"R5"`. |
| `AgenteSBC.casos_disponibles()` | Dict `{n: {titulo, iniciales, esperadas, nota}}` de los casos 1–3. |
| `AgenteSBC.proposiciones()` | Diccionario canónico código → `{desc, categoria, ranura, valor}`. |

### Claves del dict resultado

| Clave | Contenido |
|---|---|
| `iniciales` | Códigos declarados como memoria inicial. |
| `no_reconocidos` | Entradas que no resolvieron a un código ni alias. |
| `memoria` | Todos los códigos simbólicos en memoria al final (iniciales + deducidas). |
| `deducidas` | Códigos nuevos, en orden de aparición. |
| `traza` | Pasos de la inferencia: `{regla, etiqueta, conclusion, premisa, formal, tipo, deduce}` por cada regla disparada. `tipo` es `"sugerencia"` o `"alerta"` (R27, R28). En pasos de reglas custom `regla` es el string `"C<id>"` (no un int) y el paso agrega `custom: true`, `antecedentes`, `descripcion` y `salience` — ver [doc 12](12_reglas_custom_y_validacion.md). |
| `reglas_disparadas` | Referencias de regla en orden de disparo (`[5, 6, 10]`; mezcla ints base y strings `"C<id>"` custom). |
| `alertas` | Subconjunto de la traza con `tipo == "alerta"`. |
| `disparos` | Cantidad total de ejecuciones de reglas (base + custom). |
| `tope_alcanzado` | `True` si `disparos` llegó al tope `steps` (posible bucle). |
| `parseo` | Solo si se cargó con `cargar_texto`: `{codigos, reconocidos, negados}` de la interpretación NL. |
| `preguntas_sugeridas` | Cadenas casi completas detectadas por `preguntas.py`: `[{regla, faltante, descripcion_faltante, presentes, pregunta}]` — ver [doc 11](11_lenguaje_natural_y_aprendizaje.md). |
| `certezas` | Estadística empírica por regla disparada en el historial: `{regla: {disparos, aplicadas, exitos, fracasos, certeza}}` (Laplace; `null` sin datos). |
| `consulta_id` | Id asignado al registrar la consulta en el historial persistente. |
| `grafos` | `{"inferencia": grafo, "decisiones": grafo}` — ver [doc 09](09_grafos_de_inferencia.md). Ausente si `AgenteSBC(incluir_grafos=False)`. |

### Aliases aceptados

`cargar_hechos` y `--hechos` aceptan el código formal en cualquier
capitalización (`"M"`, `"bc"`) o aliases normalizados en español
(minúsculas, sin tildes). Selección de los más útiles:

| Alias | Código | Alias | Código |
|---|---|---|---|
| `frio` | M | `quiebre`, `faltante` | BC |
| `familia` | W | `domingo tarde` | BF |
| `jovenes` | Y | `carnicerias cerradas` | BG |
| `domingo` | B | `negocios abiertos` | BD |
| `fin de semana` | A | `carne oscura` | BI |
| `quincena` | Q | `aumento carne` | BK |
| `soleado` | R | `aumento bebida` | BM |
| `grupos grandes` | S | `cerveza` / `hielo` | AA / AJ |
| `partido` | E | `carne` | AU |
| `desfile` | I | `comanda carne` | AY |

La tabla completa está en `FRASES` de `backend/motor_sbc/lenguaje.py`
(la misma que usa el parser de texto libre; `resolver_codigo` la aplica a
entradas discretas). Los alias se normalizan (minúsculas, sin tildes,
espacios colapsados) y el agrupado greedy permite escribirlos sin comillas:
`sbc --hechos quiebre domingo tarde carnicerias cerradas` resuelve a
`BC, BF, BG`.

---

## 6. Relación con la consola histórica

La interfaz de consola original del informe (menú numerado + `--caso`/
`--detalle`, ex `interfaz.py` de `implementacion/`) fue reemplazada por la
CLI `sbc` y el REPL `sbc>` de este manual. Su lógica sobrevive repartida:

* el cuestionario de hechos del día vive en `motor_sbc.carga_interactiva`
  (`cargar_interactivo_completo`, `con_simbolicos`), compartido por
  `--interactivo` y el comando `interactivo` del REPL;
* el formato de salida (Sugerencia/ALERTA + resumen de decisiones) lo
  comparten `motor_sbc.cli` y `motor_sbc.repl`;
* el menú numerado queda superado por los comandos del REPL (`caso`,
  `hechos`, `interactivo`, `consultar`, `limpiar`, `ayuda`, `salir`).

---

## 7. Referencias cruzadas

* Lenguaje natural, feedback/certeza y preguntas del motor: [doc 11](11_lenguaje_natural_y_aprendizaje.md).
* Reglas custom, validación y post-cadena: [doc 12](12_reglas_custom_y_validacion.md).
* Referencia completa de la API REST con ejemplos: [doc 13](13_api_rest.md).
* Grafos, replay y exportación: [doc 09 – Grafos de inferencia](09_grafos_de_inferencia.md).
* Instalación, pruebas y mantenimiento: [doc 05 – Manual de desarrollo](05_manual_desarrollador.md).
* Casos formales y trazas esperadas: [doc 04 – Casos de uso](04_casos_de_uso_y_trazabilidad.md).
* Catálogo de reglas R1–R30: [doc 03 – Base de reglas](03_base_de_reglas.md).
