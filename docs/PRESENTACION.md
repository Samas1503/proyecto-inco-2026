# Presentación y defensa — SBC de optimización de inventarios

Guía para exponer y defender el proyecto (InCo 2026, FI-UNJu, Grupo 02):
narrativa sugerida, datos técnicos de respaldo, guion de demo copiable y
FAQ anticipado. Todo el contenido está verificado contra el código y la
suite de 113 pruebas.

## 1. Narrativa en 7 pasos (~15 min)

### Paso 1 — El problema (1 min)

Un restaurante decide compras, menú y personal todos los días con
información dispersa: clima, eventos, reservas, stock, crisis de
proveedores. Modelamos ese razonamiento experto como un **sistema basado
en conocimiento**: 30 reglas de producción (R1–R30) sobre 66
proposiciones (A–BN) organizadas en un diccionario con categorías y
ranuras de marco.

### Paso 2 — La arquitectura (2 min)

* **Motor de inferencia**: encadenamiento hacia adelante con **Experta**
  (RETE en Python). Tres módulos de reglas integrados por herencia
  múltiple en `MotorCompleto`.
* **Representación híbrida**: marcos semánticos + hechos proposicionales
  (`HechoSimbolico`); guardas `NOT` para no repetir disparos.
* **`AgenteSBC`**: fachada única —CLI, REPL, API REST y la web consumen el
  mismo resultado estructurado (traza, grafos, certezas, preguntas).
* **Canales**: CLI `sbc`, REPL `sbc>`, dashboard React (`web/`) en Vercel,
  copia local Python-puro (`frontend/`) con ejecutable PyInstaller.

> Mostrar el diagrama del README (mermaid): experto ↔ reglas ↔ motor ↔
> canales ↔ usuario.

### Paso 3 — La inferencia explicada (3 min)

Cada consulta devuelve **no solo el qué sino el porqué**: traza paso a
paso con premisa/conclusión/forma lógica, grafo de inferencia completo y
grafo de decisiones (solo lo que justifica las acciones). El replay por
ciclo (`--paso-a-paso`, comando `paso`) muestra la memoria creciendo ciclo
a ciclo —material didáctico de por sí.

### Paso 4 — El lenguaje natural (2 min)

El usuario no escribe códigos: *"es domingo por la tarde, no tengo carne
y las carnicerías están cerradas"* se parsea a `BF, BC, AU, BG` (+`B`
implicado) con un scanner determinista de 132 frases. Transparente:
informa qué reconoció y qué negó. **No es un LLM** —es deliberadamente
auditable.

### Paso 5 — El ciclo de mejora (3 min)

La novedad del sistema: no quedó una base fija.

1. Cada consulta se registra en el **historial** (SQLite local / Neon
   Postgres en producción).
2. El usuario reporta **feedback** (¿aplicó? ¿funcionó?) → **certeza
   empírica** por regla con Laplace `(éxitos+1)/(conocidos+2)`.
3. El motor **pregunta** cuando una cadena quedó a un hecho de dispararse
   (metarazonamiento: solo premisas de ENTRADA).
4. El experto **edita la base** con reglas custom: el validador simula
   **490 escenarios** antes de aceptar (27 ms por análisis).

### Paso 6 — La demo en vivo (3 min)

Guion en §3 —tres actos: consulta NL de crisis, ciclo feedback→certeza,
creación de regla custom con validación en vivo.

### Paso 7 — Limitaciones y cierre (1 min)

Conflicto abierto R26/R27 en escenarios mixtos, sin stock numérico, base
construida con una sola experta, explicación estática. El sistema es un
**prototipo académico honesto**: cada limitación está documentada, no
oculta.

## 2. Tabla de datos técnicos (para la defensa)

| Dato | Valor | Dónde se verifica |
|---|---|---|
| Reglas | 30 (R1–R30) | `GET /reglas`, doc 03 |
| Proposiciones | 66 (A–BN) | `GET /proposiciones` |
| Proposiciones de entrada | 31 | `preguntas.proposiciones_de_entrada()` |
| Frases del parser NL | 132, cubre 29/31 entradas | `lenguaje.FRASES` |
| Tests | 113 OK | `cd backend && python -m unittest discover -s tests` |
| Corpus de simulación | 490 escenarios | `analisis._corpus_escenarios()` |
| Latencia `analizar_regla` | ~27 ms | medido |
| Latencia consulta con grafos | ~39 ms | medido (caso 3) |
| Decisiones en corpus base | 438/490 escenarios | `decisiones_antes` de una validación |
| Deploy | Vercel serverless + Neon Postgres | docs 10, `sbc-backend-phi.vercel.app` |
| Stack | Experta 1.9.4 · FastAPI · React 18 + Vite · SQLite/Postgres | pyproject |

## 3. Guion de demo (copiable)

Preparación (una terminal):

```bash
cd proyecto-inco-2026
.venv/bin/python -m uvicorn motor_sbc.api:app --port 8000   # API local
# web: https://sbc-frontend-chi.vercel.app  (o cd web && npm run dev)
```

### Acto 1 — consulta en lenguaje natural (crisis de stock)

```bash
curl -s -X POST http://localhost:8000/consultar \
  -H 'Content-Type: application/json' \
  -d '{"texto":"es domingo por la tarde, no tengo carne y las carnicerías están cerradas","incluir_grafos":false}'
```

Señalar en la respuesta:

* `parseo.reconocidos`: `"no tengo"`→`BC`, `"carne"`→`AU` (la negación NO
  se propaga de más —el `no` fue consumido por el match de crisis);
* `parseo` incluye `B` **implicado** por `BF` (domingo por la tarde ⇒
  domingo);
* `reglas_disparadas: [1, 27, 22, 23]` —incluye la **alerta** R27:
  *"dar de baja el producto y ofrecer una alternativa"*;
* en la web: mismo texto por el chat → panel "Interpretación" + alerta
  destacada + traza navegable.

### Acto 2 — ciclo feedback → certeza

```bash
# el negocio aplicó R27 y funcionó:
curl -s -X POST http://localhost:8000/feedback \
  -H 'Content-Type: application/json' \
  -d '{"regla":27,"aplicada":true,"funciono":true,"nota":"se dio de baja y salvó el servicio"}'

curl -s http://localhost:8000/estadisticas
# → "27": {disparos: N, aplicadas: 1, exitos: 1, certeza: 0.666…}  (Laplace)
```

Narrar: el sistema no decide por certeza, pero el experto ve qué reglas
funcionan en la práctica —evidencia para refinar la base.

### Acto 3 — regla custom con validación en vivo

```bash
# 1) candidata útil: dueña ausente + compra diaria -> delegar recepción (AL)
curl -s -X POST http://localhost:8000/reglas/validar \
  -H 'Content-Type: application/json' \
  -d '{"antecedentes":["AH","AE"],"consecuentes":["AL"]}'
# → veredicto "mejora": profundiza en 1 escenario y puede alimentar R18

# 2) candidata contradictoria (choca con R27):
curl -s -X POST http://localhost:8000/reglas/validar \
  -H 'Content-Type: application/json' \
  -d '{"antecedentes":["BC","BF","BG"],"consecuentes":["BE"]}'
# → veredicto "empeora": oposicion_directa con R27 (BE↔BH)

# 3) antecedente imposible (mutex):
curl -s -X POST http://localhost:8000/reglas \
  -H 'Content-Type: application/json' \
  -d '{"antecedentes":["W","Y"],"consecuentes":["AA"]}'
# → HTTP 422: "W y Y son mutuamente excluyentes" (familia XOR jóvenes)

# 4) persistir la buena y verla disparar en la post-cadena:
curl -s -X POST http://localhost:8000/reglas \
  -H 'Content-Type: application/json' \
  -d '{"antecedentes":["AH","AE"],"consecuentes":["AL"],
       "descripcion":"dueña ausente + compra diaria: delegar recepción","salience":5}'
curl -s -X POST http://localhost:8000/consultar \
  -H 'Content-Type: application/json' \
  -d '{"hechos":["AH","AE"],"incluir_grafos":false}'
# → reglas_disparadas: [14,15,16,"C2"] — la traza muestra el paso custom
```

En la web (vista Knowledge): mismo ejercicio visual —el constructor
valida con debounce mientras se tipea, el veredicto se ve antes de
guardar, y la regla aparece en la lista con su toggle.

## 4. FAQ anticipado

**¿Por qué Experta y no CLIPS/drools?** Experta es el port canónico de
CLIPS a Python: mismo modelo de producción (RETE, agenda, refraction),
integración directa con el resto del stack (FastAPI, pytest) sin proceso
externo. Versión fijada 1.9.4 + frozendict 1.2 por compatibilidad (doc 05 §2).

**¿El parser NL es un modelo de lenguaje?** No: scanner determinista de
132 frases curadas con matching global por longitud, tolerancia a relleno
y ventana de negación de 3 palabras. Elegido deliberadamente: la
interpretación es 100% auditable y el usuario siempre ve qué se entendió
—crítico para un sistema que recomienda acciones de negocio (doc 11 §1).

**¿Cómo evitan que una regla custom rompa la base?** Tres capas: errores
duros bloquean el alta (antecedente insatisfacible, tautología, códigos
inexistentes); el análisis informa contradicciones (oposición directa,
co-disparo conflictivo, ciclos) y solapamientos; y la simulación corre
490 escenarios midiendo decisiones y conflictos antes/después → veredicto
(doc 12 §5–7).

**¿Por qué las custom no se inyectan en Experta?** Modificar la red RETE
de una clase compilada es frágil. La post-cadena booleana sobre la
memoria resultante es semánticamente equivalente para reglas AND
positivas, con punto fijo base↔custom y una sola ejecución por regla
(doc 12 §8).

**¿Qué es la certeza empírica?** Tasa de éxito observada de cada regla
según el feedback de los usuarios, con suavizado de Laplace
`(éxitos+1)/(conocidos+2)` —prior honesto 0.5 sin datos. Es evidencia
para el experto, no un peso que altere la inferencia (doc 11 §2).

**¿Las preguntas sugeridas son hardcodeadas?** No: se derivan en cada
consulta de `REGLAS_FORMAL` —reglas AND a exactamente una premisa de
disparar, donde la faltante sea de ENTRADA (observable, no deducible por
otra regla). Metarazonamiento sobre la estructura de la base, no
heurística de strings (doc 11 §3).

**¿Persistencia en serverless?** SQLite local en desarrollo; en Vercel el
filesystem es efímero, así que producción usa Neon Postgres vía
`SBC_DATABASE_URL` + psycopg. Mismo `historial.py`, esquema auto-creado,
y si la DB falla la consulta sigue (degradación segura) (doc 10 §8).

**¿Qué pasa con el conflicto R26/R27?** Documentado como limitación
abierta (doc 06 §6): con `BC+BD+BF+BG` el sistema co-dispara "comprar de
urgencia" y "dar de baja". Es un conflicto real del dominio —y es
exactamente el patrón que el validador usa para detectar reglas custom
conflictivas (`OPOSICIONES`).

**¿Cómo reproducir el entorno?** `pip install -r requirements.txt`
(editable `-e ./backend`); para el deploy exacto:
`pip install -r backend/requirements-deploy.txt -e ./backend`.
Python 3.9+ (probado en 3.12), 113 tests con `python -m unittest
discover -s tests`.

**¿Dónde está corriendo?** Producción real:
`https://sbc-backend-phi.vercel.app` (API, Swagger en `/docs`) +
`https://sbc-frontend-chi.vercel.app` (dashboard). Local: CLI `sbc`,
REPL, copia `frontend/` con `servir.py` o el ejecutable PyInstaller
(descargable de GitHub Releases).

**¿Por qué no stock numérico?** Decisión de alcance: el sistema razona
sobre *decisiones* de inventario (qué comprar, cuándo, cómo reaccionar a
crisis), no sobre cantidades. El inventario numérico es trabajo futuro
documentado (doc 07 §6).

**¿Streamlit?** Fue la primera interfaz (eliminada); hoy la UI principal
es el dashboard React, y la copia local sirve su build estático con
Python puro —sin node en producción local. La historia está en git.

## 5. Glosario de bolsillo para exponer

| Término | Definición corta |
|---|---|
| SBC | Sistema basado en conocimiento: base de reglas + motor de inferencia |
| Encadenamiento hacia adelante | De hechos a conclusiones, hasta punto fijo |
| RETE | Red de discriminación de Experta para matcheo eficiente de reglas |
| Guarda NOT | Condición que evita re-disparar lo ya concluido |
| Marco | Representación estructurada (ranuras) complementaria a proposiciones |
| Traza | Registro paso a paso de cada regla disparada (la explicación) |
| Regla custom | AND positiva creada por el usuario, post-cadena `C<id>` |
| Veredicto | Síntesis del validador: mejora/empeora/mixto/neutro/invalida |
| Certeza empírica | Laplace sobre feedback real: `(éxitos+1)/(conocidos+2)` |
| Punto fijo | Estado donde ninguna regla nueva puede disparar |
| Deadlock (R26/R27) | Co-disparo de acciones opuestas en la crisis |

## 6. Checklist pre-defensa

- [ ] `cd backend && python -m unittest discover -s tests` → 113 OK
- [ ] `sbc --caso 3` muestra la alerta R27
- [ ] `sbc --texto "..."` del acto 1 funciona en terminal
- [ ] API levantada y `/docs` abre Swagger
- [ ] Dashboard abre y el chat responde (producción o `npm run dev`)
- [ ] `frontend/servir.py` corre la copia local sin node
- [ ] Proyector/testeado: traza legible, panel de interpretación visible
