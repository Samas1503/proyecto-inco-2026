# 12 – Reglas custom: edición interactiva de la base de conocimiento

Este documento describe la pieza final del ciclo de mejora: el **constructor
interactivo de reglas** con el que el experto extiende la base R1–R30
sin tocar código. Cubre el modelo de regla custom, el validador
`analisis.py` (tablas de dominio, contradicciones, solapamientos,
simulación de impacto), el diseño de ejecución en post-cadena
(`agente.py`) y las limitaciones honestas del enfoque.

El flujo completo, en la vista **Knowledge** del dashboard:

```text
usuario arma regla (antecedentes ∧ → consecuentes)
   │   debounce ~500 ms
   ▼
POST /reglas/validar ──► analisis.analizar_regla (estático + simulación)
   │   errores / contradicciones / solapamientos / impacto{veredicto}
   ▼
POST /reglas ──► historial.crear_regla_custom  (solo si valida)
   │
   ▼
cada consulta posterior ejecuta la POST-CADENA base ↔ custom
```

## 1. Modelo de la regla custom

Una regla custom es un **AND positivo** de códigos del diccionario:

* `antecedentes`: lista de códigos premisa —la regla dispara cuando
  **todos** están en memoria (no admite OR ni NOT: es una restricción
  deliberada del v1, ver §7);
* `consecuentes`: lista de códigos conclusión —se agregan a la memoria al
  disparar (si faltan; los que ya están no se redeclaran);
* `descripcion`: justificación legible (opcional; si está, es la
  `conclusion` que se muestra en la traza y en la UI);
* `salience`: prioridad **relativa entre custom** (mayor primero, luego
  id ascendente). No afecta a R1–R30 ni al resultado —en inferencia
  monótona el orden solo ordena la traza.

Se persiste en la tabla `reglas_custom` del historial con **borrado
lógico** (`activa=0`): las consultas históricas que registraron `"C<id>"`
en su traza conservan así la fila que explica de qué regla se trataba
(trazabilidad de la memoria empírica).

## 2. El validador: `analizar_regla(antecedentes, consecuentes, salience)`

Servicio de `analisis.py`. Antes de persistir, contrasta la candidata con
la base formal (`REGLAS_FORMAL`, R1..R30) y responde las tres preguntas
que haría un experto de dominio:

1. **¿Es bien formada?** → `errores` (duros, bloquean el alta);
2. **¿Se pelea con lo que ya hay o es redundante?** → `contradicciones`
   y `solapamientos` (informativos, no bloquean);
3. **¿Cambia algo en la práctica?** → `impacto` (simulación comparativa
   sobre un corpus de escenarios, con `veredicto`).

`salience` se acepta por contrato pero **no altera el análisis** (en
inferencia monótona el orden no cambia la memoria final).

### Contrato de respuesta

```json
{
  "errores": ["..."],
  "contradicciones": [{"tipo": "oposicion_directa", "regla": 27, "explicacion": "..."}],
  "solapamientos": [{"tipo": "mismo_consecuente", "regla": 6, "explicacion": "..."}],
  "impacto": {
    "veredicto": "mejora | empeora | mixto | neutro | invalida",
    "resumen": "...",
    "escenarios_simulados": 490,
    "decisiones_antes": 0, "decisiones_despues": 0,
    "conflictos_antes": 0, "conflictos_despues": 0,
    "escenarios_nuevos_con_decision": 0,
    "habilita_reglas": [22],
    "nunca_dispara": false,
    "razones": ["..."]
  },
  "valida": true
}
```

## 3. Errores duros (bloquean el alta)

* regla sin antecedentes o sin consecuentes;
* código inexistente en `DICCIONARIO_PROPOSICIONES` (A..BN);
* **tautología circular**: un mismo código como antecedente y
  consecuente;
* **antecedente insatisfacible**: combina un par de `EXCLUSIONES_MUTUAS`
  (nunca pueden ser ciertos a la vez — la regla estaría muerta por
  definición del dominio).

## 4. Tablas curadas de dominio

Las dos tablas de `analisis.py` codifican a mano lo que un experto sabe
del dominio y la sintaxis de códigos no expresa.

### 4.1 `EXCLUSIONES_MUTUAS` (9 pares)

Pares que **no pueden ser ciertos a la vez** porque son valores distintos
de una misma ranura monovaluada del marco (el "evento del día", el "tipo
de cliente", "el producto en cuestión"...). Un antecedente que los
combina es insatisfacible:

| Par | Ranura monovaluada | Por qué se excluyen |
|---|---|---|
| `E ↔ I` | evento cabeza del día | no puede ser partido Y desfile a la vez |
| `W ↔ Y` | tipo de cliente predominante | familia o jóvenes, no ambos |
| `X ↔ Z` | preferencia de consumo (deducible) | menú al plato XOR bebidas+sándwiches |
| `AA ↔ AJ`, `AA ↔ AU`, `AJ ↔ AU` | producto bajo análisis (ranura `nombre`) | cerveza / hielo / carne: "el producto" es uno solo por consulta |
| `AC ↔ AO`, `AC ↔ AS`, `AO ↔ AS` | categoría del insumo (ranura `categoria`) | pizza_y_aderezos / bebidas_generales / perecedero_diario |

### 4.2 `OPOSICIONES` (7 pares)

Pares de **acciones** contradictorias: recomendar ambas a la vez es un
conflicto operativo aunque el motor las deduzca felizmente. El patrón
canónico es el deadlock documentado **R26/R27** (doc 06 §6): con
`BC+BD+BF+BG` el sistema co-dispara "comprar de urgencia" (BE) y "dar de
baja el producto" (BH).

| Par | Conflicto operativo |
|---|---|
| `BE ↔ BH` | crisis: reponer de urgencia vs dar de baja (R26 vs R27) |
| `C ↔ K`, `D ↔ K` | abastecimiento expansivo vs expectativa de demanda reducida |
| `C ↔ L`, `D ↔ L` | abastecimiento expansivo vs evitar sobrestock |
| `F ↔ K` | planificar más turnos de personal vs expectativa reducida |
| `AK ↔ AN` | origen de compra: quedarse con proveedores fijos vs cambiar |

### 4.3 Decisiones deliberadas (NO son mutex ni opuestas)

Igual de importante que lo que está en las tablas es lo que se decidió
**no** poner (docstring del módulo):

* `G/H` ("comprar gradual"/"no de golpe"), `N/O/P` (menú caliente +
  habitual + sándwiches) y `U/V` se concluyen **juntos** desde la misma
  regla o familia: compatibles por diseño.
* `AB/AD` son prioridades por producto (cerveza muy rápida, pizza
  rápida): coexisten en una consulta multi-insumo.
* `A` y `B` (fin de semana / domingo) no se excluyen: domingo **es** fin
  de semana; R1 usa OR justamente porque son valores alternativos del día.
* `BD/BG` (cercanos abiertos / carnicerías cerradas) **deben coexistir**:
  el deadlock R26/R27 requiere ambos a la vez.
* `AE/AQ/BA` son eventos operativos que pueden coincidir en el día (la
  compra diaria y la llegada de mercadería no se contradicen).

## 5. Contradicciones detectadas (informativas)

`tipo` + `regla` (la base involucrada, o `null` si es interna) +
`explicacion` en español:

| Tipo | Qué detecta |
|---|---|
| `insatisfacible` | El antecedente combina excluyentes de dominio (también figura como error duro). |
| `conflicto_acciones` | Tres variantes: la regla concluye pares contradictorios entre sí; con `X` como antecedente concluye `Y` que lo contradice; o **puede co-disparar** con una regla existente (antecedentes compatibles) concluyendo acciones opuestas —el patrón R26/R27. |
| `oposicion_directa` | Mismo antecedente (o subsumido) que una regla existente pero con conclusiones opuestas: el **co-disparo está garantizado** —AND: sus premisas ya están entre los antecedentes de la candidata; OR: alguna compartida basta. |
| `ciclo` | Los consecuentes derivan (vía R1..R30) algún antecedente: la regla realimenta su propio disparo. Con memoria monótona termina, pero es casi siempre señal de modelado erróneo. Se reporta la cadena (`X -> R22 -> Y -> ...`). |

## 6. Solapamientos estructurales (informativos)

| Tipo | Significado |
|---|---|
| `identica` | Mismas premisas (AND) y mismas conclusiones que una regla existente. |
| `subsumida` | Una existente dispara **siempre** que la candidata y concluye al menos lo mismo → la candidata es redundante. |
| `subsume` | La candidata dispara siempre que la existente y concluye al menos lo mismo → la existente queda redundante. |
| `mismo_consecuente` | Comparte alguna conclusión con una existente (solo informativo). |

## 7. Simulación de impacto: mini-motor + corpus de 490 escenarios

### 7.1 El mini-motor booleano

La simulación **no usa Experta**: corre un encadenador booleano puro
sobre `REGLAS_FORMAL` (AND/OR de premisas hasta punto fijo, cada regla
dispara una sola vez). Es deliberadamente simple y rápido: simula ~500
escenarios en milisegundos y es reproducible (medido: `analizar_regla`
completo ≈ **27 ms**).

Fidelidad respecto del motor real (verificada contra `test_casos`):

* **Canal de consulta por códigos**: exacto —cada regla experta matchea
  el código vía sus alternativas OR, así que el modelo proposicional por
  códigos es fiel para `/consultar` y `--hechos`.
* **Casos formales con marcos**: los loaders declaran además marcos
  semánticos (`Contexto(dia="domingo")` sin código B); el mini-motor no
  modela ranuras de marco y lo compensa expandiendo `IMPLICACIONES`
  (BF→B), con lo que el caso 3 reproduce su traza documentada `[R1, R27]`.
  **Limitación honesta**: una consulta por códigos crudos `[BC, BF, BG]`
  no dispara R1 en el motor real (falta el marco); la simulación sí lo
  hace por la expansión —es la lectura *semántica* del escenario.
* **Guardas NOT**: `_GUARDAS` reproduce el AND de `NOT(HechoSimbolico)`
  de cada `@Rule` —la regla solo dispara si todas sus proposiciones de
  guarda están ausentes. R22 es la excepción real: guarda solo `AV` y
  declara `AW` extra para romper el deadlock de la cadena de la carne
  (doc 06 §5).
* **Salience**: se ignora. En un sistema monótono el orden de disparo no
  cambia la memoria final, solo la traza.
* **Reglas extra** (la candidata, como `"C0"`): semántica de post-cadena
  —dispara cuando las premisas están y queda **al menos un** consecuente
  por aportar (a diferencia de las base, cuya guarda exige todos los
  consecuentes ausentes). Así la simulación es fiel al runtime.

### 7.2 El corpus

`_corpus_escenarios()` arma **490 escenarios**:

1. cada proposición de **ENTRADA** individual (31 singles —las
   observables que el usuario puede afirmar, ver `preguntas.py`);
2. todo **par** de entradas compatibles (se excluyen pares mutex: serían
   escenarios imposibles por definición del dominio);
3. los iniciales de los tres casos formales (algunos son ternas que los
   pares no cubren: `{Q,R,S}`, `{BC,BF,BG}`).

### 7.3 Métricas y veredicto

Para cada escenario se corre con y sin la candidata:

* **decisión** = el escenario dispara al menos una regla;
* **conflicto** = la memoria final contiene un par de
  `PARES_CONTRADICTORIOS` (mutex ∪ oposiciones);
* como el sistema es **monótono**, agregar una regla nunca *reduce*
  decisiones ni conflictos: solo puede sumar.

| Métrica | Lectura |
|---|---|
| `escenarios_simulados` | 490 |
| `decisiones_antes/despues` | Cobertura del sistema sin/con la candidata |
| `conflictos_antes/despues` | Escenarios que terminan con pares contradictorios |
| `escenarios_nuevos_con_decision` | Escenarios antes "muertos" que ahora deciden |
| `_escenarios_ampliados` (interno) | La memoria creció **sin** quedar en conflicto —crecer solo agregando contradicciones no cuenta como mejora (caso canónico: `{BC,BD} → BH`) |
| `habilita_reglas` | Reglas base cuyas premisas comparten consecuentes con la candidata: puede **alimentar** cadenas existentes |
| `nunca_dispara` | La candidata no dispara en ningún escenario del corpus |

**Veredicto** (`_veredicto`):

* `invalida` —hay errores duros;
* `empeora` —suben conflictos, oposición directa, ciclo o conclusiones
  auto-contradictorias;
* `mejora` —cubre escenarios antes muertos o profundiza la inferencia
  limpia;
* `mixto` —ambas señales a la vez;
* `neutro` —no cambia ninguna deducción (redundante o inalcanzable).

El `resumen` + `razones` explican el veredicto en español llano ("agrega
decisiones en 3 escenario(s) que antes quedaban sin respuesta",
"introduce conflictos en 2 escenario(s): co-dispara acciones opuestas —
el patrón del deadlock R26/R27", "puede alimentar reglas existentes
(R22)").

## 8. Ejecución: la post-cadena de `agente.py`

### 8.1 Por qué post-cadena y no inyección en Experta

Las reglas custom **no se inyectan en la red RETE de Experta** en runtime
—agregar un `@Rule` a una clase ya compilada es cirugía frágil de sus
patrones. En cambio `_encadenar_reglas_custom` las evalúa como una capa
de encadenamiento booleano AND sobre la memoria resultante del motor
—**semánticamente equivalente** para reglas AND positivas.

### 8.2 Algoritmo (punto fijo base ↔ custom)

```text
reglas = historial.listar_reglas_custom(solo_activas=True)
orden  = salience desc, luego id asc
repetir:
    para cada custom (en orden):
        si ya disparó          → skip
        si falta algún antecedente → skip
        si TODOS los consecuentes ya están → skip   (guarda NOT análoga)
        declarar consecuentes nuevos como HechoSimbolico
        traza += paso_custom(regla="C<id>", custom=true, ...)
    si ninguna disparó → fin
    relanzar motor.run()         # los hechos nuevos pueden habilitar R1..R30
hasta punto fijo o tope `steps`
```

Propiedades:

* dispara cuando **todos** los antecedentes están;
* aporta solo los consecuentes que falten (la guarda "no dispara si no
  aporta nada" es el análogo de las guardas NOT de R1..R30, pero
  completando el conjunto en vez de exigirlo vacío);
* cada custom dispara **una única vez** por consulta (monotonía);
* si un consecuente custom habilita reglas base, `motor.run()` se
  relanza (Experta reanuda su agenda con los hechos nuevos) y se itera
  hasta punto fijo global base ↔ custom;
* **degradación segura**: si `historial` falla, la consulta continúa sin
  reglas custom —el historial nunca rompe una consulta.

### 8.3 Paso de traza custom

Mismo formato que R1..R30, con `regla` = string `"C<id>"` (contrato: el
frontend ya fue avisado de que no siempre es int) y campos extra:

```json
{"regla": "C3", "etiqueta": "R_C3",
 "premisa": "quiebre de stock (BC) y negocios cercanos abiertos (BD)",
 "conclusion": "<descripcion o lista de consecuentes>",
 "formal": "BC ∧ BD → BE", "tipo": "sugerencia",
 "deduce": ["BE"], "custom": true,
 "antecedentes": ["BC", "BD"], "descripcion": "...", "salience": 0}
```

Las estadísticas de `estadisticas_reglas()` llevan la misma contabilidad
para `"C<id>"` que para los enteros 1..30: las reglas custom también
acumulan disparos y certeza empírica vía feedback.

## 9. Limitaciones honestas

* **Solo AND positivas**: no OR ni NOT —la UI y el validador rechazan de
  entrada lo que la post-cadena no ejecuta fielmente (restricción de v1,
  elegida para que "lo que se valida es lo que corre").
* **Consecuentes solo agregan**: una custom no puede retractar ni negar
  una deducción del motor —puede *complementar* la base, no corregirla.
  Para corregir una regla base hay que editar el código (doc 05).
* **El validador es heurístico, no un demostrador**: las tablas de
  exclusión/oposición están curadas a mano y el corpus es de escenarios
  de ≤2 entradas + los 3 casos; un conflicto que solo emerge con 3+
  entradas raras puede escapar.
* **La simulación es la lectura semántica**: sobre el canal de marcos
  puede divergir del motor real (el caso BF→B documentado en §7.1); sobre
  el canal de códigos es exacta.
* **Falso positivo conocido en `oposicion_directa`**: la detección exige
  que ambas reglas toquen el mismo par opuesto sin contenerlo completo,
  pero **no verifica que concluyan lados distintos**. Una candidata
  idéntica a R26 (`BC∧BD→BE`) se reporta a la vez como `identica` y como
  `oposicion_directa` con R26 —lectura conservadora: preferimos
  sobreavisar a dejar pasar un conflicto.
* **Sin control de versiones de reglas**: el borrado lógico preserva
  trazabilidad pero no hay diff ni rollback formal entre versiones de la
  base.

## 10. Referencias cruzadas

* API del constructor (`/reglas/validar`, `POST /reglas`, `/reglas/custom`,
  `DELETE`): [doc 13](13_api_rest.md).
* Claves `certezas`, `traza` custom y dict resultado: [doc 08](08_manual_del_agente.md).
* El deadlock R26/R27 que motiva `OPOSICIONES`: [doc 06 §5–6](06_auditoria_bucles_deadlocks.md).
* Tabla `REGLAS_FORMAL` subyacente: [doc 09](09_grafos_de_inferencia.md).
* Persistencia (`reglas_custom`, borrado lógico, Postgres/SQLite): [doc 11 §2](11_lenguaje_natural_y_aprendizaje.md).
