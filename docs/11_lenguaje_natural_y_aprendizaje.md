# 11 – Lenguaje natural y ciclo de mejora de la base de conocimiento

Este documento describe los tres mecanismos con los que el sistema
**absorbe evidencia del mundo real**: el parser de consultas en lenguaje
natural (`lenguaje.py`), el historial persistente con feedback y certeza
empírica (`historial.py`) y las preguntas que el propio motor sugiere
cuando una cadena de inferencia quedó a un hecho de dispararse
(`preguntas.py`). La cuarta pieza del ciclo —la edición interactiva de la
base de conocimiento mediante reglas custom— tiene documento propio:
[doc 12](12_reglas_custom_y_validacion.md).

## 1. Parser de lenguaje natural (`lenguaje.py`)

Convierte texto libre en español (*"hace frío y vienen familias con
niños"*) en proposiciones del diccionario canónico (`M`, `W`), que son la
entrada del encadenamiento. **No es un modelo de lenguaje**: es un
scanner determinista por coincidencia de frases curadas. La transparencia
es deliberada —el sistema siempre informa qué reconoció y qué descartó,
para que el usuario pueda corregir la consulta en vez de confiar en una
caja negra.

### 1.1 La tabla `FRASES`

`FRASES` es un diccionario **frase → código** con **132 frases curadas**
del dominio (las claves van normalizadas: minúsculas, sin tildes, espacios
simples). Cubre **29 de las 31 proposiciones de entrada** del sistema
(las que el usuario puede observar y afirmar; las conclusiones las deduce
el motor). Las dos entradas sin frase son **`AL`** y **`AM`** —hoy solo
pueden cargarse por código o por su descripción exacta del diccionario.

Agrupación por dominio (selección representativa):

| Dominio | Ejemplos de frases | Código |
|---|---|---|
| Contexto temporal | `fin de semana`, `finde`, `domingo`, `domingo por la tarde`, `tarde del domingo` | A, B, BF |
| Eventos | `partido`, `boca river`, `superclasico`, `desfile 23`, `23 de agosto`, `competencia alta` | E, I, J |
| Clima y fecha | `hace frio`, `dia frio`, `quincena`, `cobraron`, `fin de mes`, `dia de pago`, `hace calor`, `dia soleado` | M, Q, R |
| Clientes | `familias con ninos`, `grupo de jovenes`, `reservas de grupos grandes` | W, Y, S |
| Productos | `cerveza`, `prepizza`, `queso`, `hielo`, `gaseosa`, `vino`, `compra diaria`, `comida diaria` | AA, AC, AJ, AO, AE, AS |
| Operación | `la duena no esta`, `ausente la duena`, `mercaderia`, `llega mercaderia`, `comanda de carne`, `pedido de carne` | AH, AQ, BA, AY |
| Crisis y stock | `quiebre de stock`, `me quede sin`, `no tengo`, `negocios cercanos abiertos`, `carnicerias cerradas`, `carne oscura`, `subio la carne`, `subio la bebida` | BC, BD, BG, BI, BK, BM |

### 1.2 Pipeline de `parsear(texto)`

```text
texto ─► tokenizar (minúsculas, sin tildes, sin puntuación)
      ─► _comprimir (descarta palabras de RELLENO, conserva índices)
      ─► búsqueda exhaustiva de TODOS los matches sobre tokens comprimidos
      ─► selección global por longitud (más larga primero)
      ─► ventana de negación (3 palabras previas no consumidas)
      ─► expansión por IMPLICACIONES
      ─► {codigos, reconocidos, negados}
```

1. **Normalización y tokenización.** `tokenizar` baja a minúsculas,
   elimina tildes (NFD sin marcas `Mn`), reemplaza puntuación por
   espacios y colapsa espacios. `"¿Hace frío?"` → `["hace", "frio"]`.
2. **Compresión.** Las palabras de `RELLENO` (~40: artículos,
   preposiciones, copulativas, `hoy`, `hay`, `muy`, `tambien`...) se
   eliminan del flujo conservando `(token, índice_original)`. Las frases
   de `FRASES` se precomprimen igual en `_FRASES_COMPRIMIDAS`, de modo que
   *"estamos a fin de mes"* ≡ `"fin de mes"` y *"la competencia está
   alta"* ≡ `"competencia alta"`. **Regla de oro del diseño**: `RELLENO`
   nunca incluye negadores (`no`, `sin`) ni verbos que forman parte de
   frases clave (`tengo`); si dos frases comprimidas colisionan hacia
   códigos distintos, el módulo falla al importar con `RuntimeError`
   (ambigüedad real, detectada en diseño).
3. **Búsqueda exhaustiva.** Primera pasada: se buscan **todos** los
   matches posibles sobre el flujo comprimido, sin consumir tokens. Cada
   match guarda su span en ambos espacios (comprimido para solapamiento,
   original para negación y para reportar la frase superficial que vio el
   usuario).
4. **Selección global.** Los candidatos se ordenan por longitud
   descendente y, a igual longitud, por posición. Se aceptan en ese orden
   descartando los que solapan tokens ya ocupados. Así *"domingo por la
   tarde"* (4 tokens comprimidos → BF) siempre le gana a *"domingo"*
   (1 token → B) aunque este último empiece antes —a diferencia de un
   greedy posicional, un match corto temprano nunca puede robarle tokens
   a uno largo posterior.
5. **Ventana de negación.** Segunda pasada sobre los aceptados: si en las
   `VENTANA_NEGACION = 3` palabras originales previas al match hay algún
   token de `NEGADORES = {no, sin, nunca, jamas}` **que no haya sido
   consumido por otro match**, la frase se mueve a `negados`.
   *"no hace frío"* no carga `M`. El detalle de "no consumido" es lo que
   permite que *"no tengo carne"* cargue correctamente `BC` (quiebre:
   el `no tengo` forma parte del match de crisis) sin negar también `AU`
   (carne).
6. **Implicaciones.** `IMPLICACIONES = {"BF": ["B"]}` expande hechos que
   se desprenden trivialmente: quien dice "domingo por la tarde" también
   dice que es domingo. Reproduce lo que el marco `Contexto` hace en los
   casos formales cargados por `cargar_caso`.

### 1.3 Contrato del parseo

```python
parsear("es domingo por la tarde y no hay carne")
# {
#   "codigos":     ["BF", "B"],                # orden de aparición + implicados
#   "reconocidos": [{"codigo": "BF", "frase": "domingo por la tarde",
#                    "posicion": 2, "implicado": False},
#                   {"codigo": "B", "frase": "(implicado por domingo por la tarde)",
#                    "posicion": 2, "implicado": True}],
#   "negados":     [{"codigo": "AU", "frase": "carne", "posicion": 8}],
# }   # "no ... carne" niega AU dentro de la ventana; BF→B por IMPLICACIONES
```

Ejemplo de la negación que *no* niega de más:

```python
parsear("no tengo carne y las carnicerías están cerradas")
# codigos = ["BC", "AU", "BG"] — el "no tengo" forma parte del match de
# crisis (BC: quiebre) y se consume; ya no está disponible para negar a
# "carne" (AU), que queda reconocida como el producto en cuestión.
```

La misma tabla `FRASES` alimenta `resolver_codigo(entrada)` —la
resolución de **una** entrada discreta que usan `--hechos`, el REPL y
`cargar_hechos` (primero intenta como código formal, luego como frase
exacta). Es decir: los "aliases" del doc 08 y la tabla del parser son
una sola fuente de verdad.

### 1.4 Cómo extender el vocabulario

Para cubrir una frase nueva (o una entrada sin cobertura como `AL`/`AM`):

1. Agregar la frase normalizada a `FRASES` apuntando al código. Si
   contiene relleno, mejor escribirla ya comprimida (`"dia pago"` es
   equivalente a `"día de pago"`).
2. Correr `python -c "import motor_sbc.lenguaje"`: si colisiona con otra
   frase comprimida de código distinto, el import lo detecta.
3. Agregar un test en `backend/tests/test_lenguaje.py` (16 tests cubren
   frases, relleno, negación, implicaciones y greedy).
4. Si el hecho nuevo se desprende trivialmente de otro (como BF→B), va
   en `IMPLICACIONES`, no en `FRASES`.

**Limitaciones conocidas:** no hay stemming ni morfología (hay que curar
variantes: `frio`/`fria`, `cobro`/`cobraron`); la negación es local
(3 palabras) y no entiende construcciones distales (*"dijeron que no
vendrían familias"*); lo no reconocido se ignora en silencio —el resultado
puede quedar vacío y cada interfaz decide cómo advertirlo (la web muestra
el panel de interpretación; la CLI imprime los `negados`).

## 2. Historial persistente, feedback y certeza empírica (`historial.py`)

El historial es la **memoria empírica** del SBC: persiste cada consulta
y el feedback posterior del usuario (¿aplicó la recomendación?
¿funcionó?), y cruza ambos para estimar cuán confiable es cada regla en
la práctica. El sistema **no aprende reglas solo**: acumula la evidencia
con la que el experto humano las refina.

### 2.1 Esquema y persistencia

* **SQLite local** por defecto: `backend/datos/historial.db`
  (redireccionable con `SBC_HISTORIAL_DB`; tests usan `:memory:` o tmp).
* **Postgres** si existe `SBC_DATABASE_URL` o `DATABASE_URL` con URL
  `postgres(ql)://` —Neon en producción—: el mismo módulo cambia a
  `psycopg` y adapta el esquema (`INTEGER GENERATED ALWAYS AS IDENTITY`).
  No hay migraciones: el esquema se crea en el primer `connect`.
* Tablas: `consultas` (id, ts, fuente, texto, iniciales, reglas,
  deducidas, traza JSON), `feedback` (consulta_id, regla, aplicada,
  funciono, nota, ts), `reglas_custom` (ver doc 12).
* **Degradación segura**: si la persistencia falla, la consulta continúa
  normalmente (`consulta_id` ausente). El historial nunca rompe una
  consulta —requisito duro del diseño, testeado en `test_analisis`/
  `test_api`.

### 2.2 Certeza empírica con suavizado de Laplace

`estadisticas_reglas()` cruza `consultas` (cuántas veces se disparó cada
regla) con `feedback` (cuántas de sus recomendaciones se aplicaron y con
qué resultado), y devuelve por regla:

```
{disparos, aplicadas, exitos, fracasos, certeza}
certeza = (éxitos + 1) / (conocidos + 2)    si conocidos = éxitos + fracasos > 0
        = None                             si no hay resultados conocidos
```

El suavizado de Laplace es un **prior honesto de 0.5**: con pocas
observaciones la certeza queda cerca de 0.5 y converge a la tasa real a
medida que crece la evidencia (1 éxito → 0.67; 9/10 → 0.83). Las claves
pueden ser enteros (R1..R30) o strings `"C<id>"` (reglas custom —las
claves `"5"` en string se normalizan a int para no duplicar entradas).

### 2.3 El ciclo completo

```text
consulta ─► registrada en historial (consulta_id)
        ─► usuario aplica recomendaciones
        ─► POST /feedback {regla, aplicada, funciono, consulta_id?}
        ─► /estadisticas y certezas del próximo resultado reflejan
           la evidencia acumulada
```

En cada resultado, la clave `certezas` expone la estadística **de las
reglas que se dispararon en esa consulta** (vista Analytics de la web la
muestra agregada). Es evidencia para el experto, no un peso que el motor
use para decidir —la inferencia sigue siendo booleana.

## 3. Preguntas del motor (`preguntas.py`)

Metarazonamiento simple sobre la base de reglas: después de la
inferencia, `sugerir_preguntas(memoria, reglas_disparadas)` detecta
**cadenas casi completas** —reglas AND que quedaron a exactamente UNA
premisa de disparar— y las transforma en preguntas accionables.

Condiciones (todas necesarias):

* la regla **no se disparó** (si disparó, no hay nada que pedir);
* conector **AND** (las OR tienen semántica distinta, fuera de alcance);
* **≥ 2 premisas** (reglas de premisa única no tienen "progreso parcial");
* **exactamente una** premisa faltante y **al menos una** presente
  (progreso genuino, no regla totalmente virgen);
* la faltante es una **proposición de ENTRADA**: aparece como premisa en
  alguna regla pero **nunca como conclusión** —algo que el usuario puede
  observar y afirmar, no una proposición intermedia que el motor deduce
  en cadena (si faltara una deducible, pedírsela al usuario sería pedirle
  que haga el trabajo del motor).

`proposiciones_de_entrada()` deriva ese conjunto directamente de
`REGLAS_FORMAL`: **31 proposiciones** (`A, AA, AC, AE, AH, AJ, AL, AM,
AO, AQ, AS, AU, AY, B, BA, BC, BD, BF, BG, BI, BK, BM, E, I, J, M, Q, R,
S, W, Y`).

Contrato por pregunta sugerida:

```json
{"regla": 15, "faltante": "S",
 "descripcion_faltante": "reservas de grupos grandes",
 "presentes": ["Q", "R"],
 "pregunta": "¿reservas de grupos grandes?"}
```

La web las muestra como chips clickeables bajo la respuesta del chat
(responder la pregunta es seguir la conversación con un hecho nuevo).
Es el cierre del ciclo: en vez de devolver un resultado parcial mudo, el
sistema **indica qué dato le faltaría para razonar más**.

## 4. Puesta en conjunto

| Pieza | Módulo | Rol en el ciclo |
|---|---|---|
| Parser NL | `lenguaje.py` | Baja la barrera de entrada: consultas en español, con interpretación transparente. |
| Historial + feedback | `historial.py` | Memoria empírica: qué se consultó, qué se aplicó, qué funcionó. |
| Certeza Laplace | `historial.py` | Evidencia por regla para que el experto priorice revisiones. |
| Preguntas | `preguntas.py` | Metarazonamiento: convierte resultados parciales en diálogo. |
| Reglas custom | `analisis.py` + `agente.py` | El experto corrige/extiende la base con validación y simulación previa ([doc 12](12_reglas_custom_y_validacion.md)). |

Ninguna pieza altera la semántica del motor: la inferencia es la misma,
la evidencia se acumula alrededor y la edición pasa por un gate de
validación antes de persistir.

## 5. Referencias cruzadas

* Carga por texto en CLI/API/librería: [doc 08 §1.5](08_manual_del_agente.md).
* Constructor y validador de reglas: [doc 12](12_reglas_custom_y_validacion.md).
* Endpoints `/historial`, `/estadisticas`, `/feedback`: [doc 13](13_api_rest.md).
* `REGLAS_FORMAL` (fuente del análisis estructural): [doc 09](09_grafos_de_inferencia.md).
