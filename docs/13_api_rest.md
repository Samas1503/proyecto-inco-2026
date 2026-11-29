# 13 – API REST: referencia completa

`motor_sbc.api` (FastAPI) expone el sistema por HTTP. Todos los ejemplos de
este documento son **reales**, ejecutados contra una instancia local
(`uvicorn motor_sbc.api:app --port 8000`); en producción el mismo contrato
corre en `https://sbc-backend-phi.vercel.app` (ver [doc 10](10_despliegue_vercel_neon.md)).

```bash
# levantar local
pip install -e ./backend
uvicorn motor_sbc.api:app --port 8000
# documentación interactiva: Swagger /docs · ReDoc /redoc
```

Convenciones generales:

* CORS abierto (`allow_origins=["*"]`) — prototipo académico.
* Las consultas se **serializan con un lock de proceso** (`_CONSULTA_LOCK`):
  la traza vive en estado global de `explicacion.py`, así que dos requests
  en paralelo no pueden entremezclarse (ver [doc 08 §4](08_manual_del_agente.md)).
* Errores: `404` recurso inexistente; `422` validación de dominio
  (hechos+texto a la vez, regla fuera de 1..30, regla custom con errores
  duros).
* El resultado de inferencia es el dict de `AgenteSBC.consultar()`; sus
  claves están en [doc 08 §5](08_manual_del_agente.md).

## 1. Estado

### `GET /salud`

```bash
curl -s http://localhost:8000/salud
```

```json
{"estado": "ok", "motor": "MotorCompleto", "reglas": 30, "version": "1.0.0"}
```

## 2. Inferencia

### `POST /consultar`

Cuerpo —`hechos` **XOR** `texto` (enviar ambos o ninguno → `422`):

```json
{"hechos": ["frio", "familia"], "incluir_grafos": false}
{"texto": "es domingo por la tarde, no tengo carne y las carnicerías están cerradas"}
```

* `hechos`: códigos formales (`"M"`, `"bc"`) o aliases (`"frio"`). Los no
  reconocidos van a `no_reconocidos` sin cortar la consulta.
* `texto`: consulta en lenguaje natural (parser de `lenguaje.py`); el
  resultado agrega la clave `parseo` con la interpretación transparente.
* `incluir_grafos` (default `true`): con `false` la respuesta omite
  `grafos` (más liviana).

Respuesta real (por `hechos`, extracto):

```json
{
  "iniciales": ["M", "W"],
  "deducidas": ["N", "O", "P", "X"],
  "reglas_disparadas": [5, 6, 10],
  "disparos": 3,
  "memoria": ["M", "W", "N", "O", "P", "X"],
  "preguntas_sugeridas": [],
  "certezas": {"5": {"disparos": 3, "aplicadas": 0, "exitos": 0, "fracasos": 0, "certeza": null}},
  "consulta_id": 7,
  "traza": ["…pasos con regla/etiqueta/premisa/conclusion/formal/tipo/deduce…"],
  "no_reconocidos": [],
  "tope_alcanzado": false,
  "alertas": []
}
```

Respuesta real (por `texto` — el `parseo` muestra que `"no tengo"` se
consume como quiebre `BC` y **no** niega a `"carne"`/`AU`, y `BF→B` por
implicación):

```json
"parseo": {
  "codigos": ["BF", "BC", "AU", "BG", "B"],
  "reconocidos": [
    {"codigo": "BF", "frase": "domingo por la tarde", "posicion": 1, "implicado": false},
    {"codigo": "BC", "frase": "no tengo", "posicion": 5, "implicado": false},
    {"codigo": "AU", "frase": "carne", "posicion": 7, "implicado": false},
    {"codigo": "BG", "frase": "carnicerias estan cerradas", "posicion": 10, "implicado": false},
    {"codigo": "B", "frase": "(implicado por domingo por la tarde)", "posicion": 1, "implicado": true}
  ],
  "negados": []
}
```

→ esa consulta dispara `[1, 27, 22, 23]` (incluye la alerta R27) y deduce
`C, D, BH, AV, AW, AX`.

`422` si se mandan `hechos` y `texto` juntos:

```bash
curl -s -o /dev/null -w '%{http_code}' -X POST $API/consultar \
  -H 'Content-Type: application/json' \
  -d '{"hechos":["M"],"texto":"hola"}'   # → 422
```

### `POST /caso/{numero}`

Ejecuta un caso formal (`numero` ∈ {1, 2, 3}); `404` si no existe.
El cuerpo acepta opcionalmente `{"incluir_grafos": false}`.

```bash
curl -s -X POST $API/caso/1
# {"iniciales": ["M","W"], "deducidas": ["N","O","P","X"], "reglas_disparadas": [5,6,10], ...}
```

## 3. Conocimiento (catálogo estático)

### `GET /reglas`

Las 30 reglas con justificación estática:

```json
[
  {"numero": 1,
   "premisa": "es fin de semana o domingo (A o B)",
   "conclusion": "Aumentar la compra de mercadería (C) y surtir para mañana, tarde y noche (D)",
   "formal": "A ∨ B → C ∧ D",
   "tipo": "sugerencia",
   "deduce": ["C", "D"]},
  …30 objetos…
]
```

### `GET /reglas/{numero}`

Una regla; `404` si no existe.

```bash
curl -s $API/reglas/27
```

```json
{"numero": 27,
 "premisa": "hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG)",
 "conclusion": "Dar de baja el producto y ofrecer una alternativa (BH)",
 "formal": "BC ∧ BF ∧ BG → BH", "tipo": "alerta", "deduce": ["BH"]}
```

### `GET /proposiciones`

Diccionario canónico —**66 proposiciones** (A..BN):

```json
{"M":  {"desc": "Temperatura es frío", "categoria": "Contexto", "ranura": "temperatura", "valor": "frio"},
 "W":  {"desc": "Tipo de cliente es Familia", "categoria": "Cliente", "ranura": "tipo", "valor": "familia"},
 "BC": {"desc": "Momento es Crítico y Falta Insumo", "categoria": "Operacion", "ranura": "quiebre_stock_critico", "valor": true},
 …}
```

### `GET /casos`

Metadata de los tres casos formales:

```json
[{"numero": 1, "titulo": "Caso 1: clima frío y público familiar",
  "iniciales": ["M", "W"], "esperadas": ["N", "O", "P", "X"], "nota": null},
 {"numero": 2, "titulo": "Caso 2: quincena, sol y grupos grandes",
  "iniciales": ["Q", "R", "S"], "esperadas": ["T", "U", "V"], "nota": null},
 {"numero": 3, "titulo": "Caso 3: crisis un domingo por la tarde",
  "iniciales": ["BC", "BF", "BG"], "esperadas": ["BH"],
  "nota": "El motor completo también dispara R1 (el día es domingo) y deduce C y D."}]
```

## 4. Ciclo de mejora (historial + feedback)

### `GET /historial?limite=N`

Consultas recientes persistidas (`limite` default 20, tope 100), de la
más nueva a la más vieja:

```json
{"consultas": [
  {"id": 9, "ts": 1795951446.4550776, "fuente": "hechos", "texto": "",
   "iniciales": ["M", "W"], "reglas": [5, 6, 10]},
  {"id": 8, "ts": 1795951446.4062474, "fuente": "texto", "texto": "",
   "iniciales": ["BF", "BC", "AU", "BG", "B"], "reglas": [1, 27, 22, 23]}
]}
```

`reglas` mezcla enteros (R1..R30) y strings `"C<id>"` (custom).

### `GET /estadisticas`

Cruce consultas × feedback por regla + volumen total:

```json
{"total_consultas": 9,
 "reglas": {
   "5":  {"disparos": 3, "aplicadas": 0, "exitos": 0, "fracasos": 0, "certeza": null},
   "27": {"disparos": 3, "aplicadas": 1, "exitos": 1, "fracasos": 0, "certeza": 0.6666666666666666}}}
```

`certeza` = `(éxitos+1)/(conocidos+2)` (Laplace; `null` sin resultados
conocidos — ver [doc 11 §2](11_lenguaje_natural_y_aprendizaje.md)).

### `POST /feedback` → 201

Resultado real de una recomendación:

```json
{"regla": 27, "aplicada": true, "funciono": true,
 "nota": "se dio de baja la carne y funcionó", "consulta_id": 8}
```

* `regla` ∈ [1, 30] (fuera → `422`);
* `aplicada`: el usuario siguió la recomendación;
* `funciono`: `true`/`false`/`null` (resultado conocido o aún no);
* `nota`, `consulta_id` opcionales.

Respuesta: `{"estado": "ok", "regla": 27}`.

## 5. Reglas custom

Contrato de la regla (ver [doc 12](12_reglas_custom_y_validacion.md)):
AND positivo de códigos del diccionario.

### `POST /reglas/validar`

Analiza una candidata **sin persistirla** —es lo que llama el constructor
de la web con debounce ~500 ms mientras el usuario edita:

```bash
curl -s -X POST $API/reglas/validar -H 'Content-Type: application/json' \
  -d '{"antecedentes":["Q","J"],"consecuentes":["K"]}'
```

```json
{"errores": [],
 "contradicciones": [
   {"tipo": "conflicto_acciones", "regla": 1,
    "explicacion": "puede co-disparar con R1 (antecedentes compatibles) y concluyen acciones opuestas: C↔K, D↔K"},
   {"tipo": "conflicto_acciones", "regla": 2, "explicacion": "… F↔K …"}],
 "solapamientos": [],
 "impacto": {"veredicto": "mejora", "escenarios_simulados": 490,
             "escenarios_nuevos_con_decision": 1,
             "conflictos_antes": 0, "conflictos_despues": 0,
             "razones": ["agrega decisiones en 1 escenario(s) que antes quedaban sin respuesta", "…"]},
 "valida": true}
```

### `POST /reglas` → 201

Valida y, si no hay errores duros, persiste la regla custom:

```bash
curl -s -X POST $API/reglas -H 'Content-Type: application/json' \
  -d '{"antecedentes":["AH","AE"],"consecuentes":["AL"],
       "descripcion":"si la dueña no está y hay compra diaria, delegar la recepción",
       "salience":5}'
# → {"id": 2, "validacion": {"errores": [], "contradicciones": [...],
#     "solapamientos": [...], "impacto": {...}, "valida": true}}
```

Con errores duros → `422` con la lista en `detail`:

```json
{"detail": ["antecedente insatisfacible: W y Y son mutuamente excluyentes
 (Tipo de cliente es Familia / Tipo de cliente es Jóvenes) — nunca pueden
 ser ciertos a la vez"]}
```

### `GET /reglas/custom`

Todas las reglas custom, activas e inactivas (el editor muestra ambas):

```json
{"reglas": [
  {"id": 2, "antecedentes": ["AH", "AE"], "consecuentes": ["AL"],
   "descripcion": "si la dueña no está y hay compra diaria, delegar la recepción",
   "salience": 5, "ts": 1795951482.160241, "activa": true}
]}
```

### `DELETE /reglas/custom/{id}`

Desactiva la regla (**borrado lógico** `activa=0` —preserva la
trazabilidad de consultas históricas): `{"estado": "ok"}` · `404` si no
existe o ya está inactiva.

### Ciclo completo verificado

```bash
# 1. crear
curl -s -X POST $API/reglas -d '{"antecedentes":["AH","AE"],"consecuentes":["AL"],…}'
# 2. la consulta la ejecuta en la post-cadena:
curl -s -X POST $API/consultar -d '{"hechos":["AH","AE"],"incluir_grafos":false}'
#    reglas_disparadas: [14, 15, 16, "C2"]  — traza incluye el paso
#    {"regla":"C2","custom":true,"deduce":["AL"],"formal":"AH ∧ AE → AL",…}
# 3. desactivar
curl -s -X DELETE $API/reglas/custom/2
```

## 6. Mapa rápido

| Endpoint | Método | Uso |
|---|---|---|
| `/salud` | GET | healthcheck |
| `/consultar` | POST | inferencia por hechos o texto |
| `/caso/{n}` | POST | caso formal 1–3 |
| `/reglas`, `/reglas/{n}` | GET | catálogo estático R1–R30 |
| `/proposiciones`, `/casos` | GET | diccionario y casos formales |
| `/historial`, `/estadisticas` | GET | memoria empírica |
| `/feedback` | POST | resultado real de una recomendación |
| `/reglas/validar` | POST | análisis sin persistir |
| `/reglas` | POST | alta de regla custom |
| `/reglas/custom`, `/reglas/custom/{id}` | GET, DELETE | gestión de custom |

## 7. Referencias cruzadas

* Dict resultado y métodos `AgenteSBC`: [doc 08](08_manual_del_agente.md).
* Parser NL (qué hace `texto`): [doc 11](11_lenguaje_natural_y_aprendizaje.md).
* Semántica del validador y la post-cadena: [doc 12](12_reglas_custom_y_validacion.md).
* Deploy y URLs de producción: [doc 10](10_despliegue_vercel_neon.md).
