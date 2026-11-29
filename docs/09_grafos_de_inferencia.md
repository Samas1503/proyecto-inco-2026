# 09 – Grafos de Inferencia

El paquete `motor_sbc` convierte la traza de cada consulta en dos grafos
dirigidos (`backend/motor_sbc/grafos.py`). Ambos se devuelven como dicts
`{"nodos": [...], "aristas": [...]}` serializables a JSON dentro de la clave
`grafos` del resultado de `AgenteSBC.consultar()`:

```python
resultado["grafos"]["inferencia"]   # cronología completa
resultado["grafos"]["decisiones"]   # solo la justificación hacia acciones
```

## 1. Grafo de inferencia vs. grafo de decisiones

**Grafo de inferencia** — la traza cronológica completa de la consulta:
los hechos iniciales, cada regla disparada en su ciclo y las proposiciones
que dedujo. Es la representación fiel del encadenamiento hacia adelante.

**Grafo de decisiones** — la justificación invertida: solo los nodos que
están en algún camino causal hacia las proposiciones de tipo *acción*. Se
calcula con un recorrido hacia atrás (BFS) desde los nodos `accion`
(`acción ← regla ← premisas`), y recorta todo lo que no contribuyó a una
recomendación al usuario.

> **Qué cuenta como acción:** una proposición con `categoria == "Accion"`
> en el diccionario canónico. Las conclusiones de categoría `Cliente` o
> `Insumo` (como `X` o `AW`) son nodos `deducida`, no `accion`, aunque las
> haya producido una regla. Por eso el grafo de decisiones del Caso 1
> contiene `M → R5 → N` y `M → R6 → O, P` pero **no** `W → R10 → X`:
> `X` es una preferencia de cliente, no una acción.

```text
Caso 1 (M, W):
  inferencia  →  M, W, R5, N, R6, O, P, R10, X        (9 nodos)
  decisiones  →  M, R5, N, R6, O, P                    (6 nodos; X y R10 recortados)
```

## 2. Tipos de nodo

| `tipo` | Significado | Forma DOT | Color de relleno |
|---|---|---|---|
| `inicial` | Proposición declarada como hecho inicial (ciclo 0). | `box` | `#b7f5c8` (verde) |
| `deducida` | Proposición nueva deducida por una regla, categoría no-acción. | `ellipse` | `#bcd4ff` (azul) |
| `accion` | Proposición deducida de categoría `Accion` (recomendación). | `ellipse` | `#ffe08a` (amarillo) |
| `regla` | Regla disparada; el id es `R<n>` y lleva el `ciclo` de disparo. | `diamond` | `#ffc9a3` (naranja); `#ff9d9d` (rojo) si es de alerta (R27, R28) |

Cada nodo tiene `id`, `tipo`, `etiqueta` (`"M: Temperatura es frío"`) y
`ciclo` (0 para iniciales; número de disparo para reglas y sus conclusiones).
Los nodos `regla` agregan `alerta: true/false`.

## 3. Tipos de arista

| `tipo` | Significado | Estilo DOT |
|---|---|---|
| `premisa` | La proposición `origen` es premisa (conjuntiva) de la regla `destino`. | sólida, sin etiqueta |
| `or` | La proposición `origen` es un disyunto de la premisa formal de la regla `destino` (R1, R17). | `dashed` |
| `conclusion` | La regla `origen` dedujo la proposición `destino`. | sólida, etiquetada con el `ciclo` |

Las aristas solo se dibujan cuando la premisa está presente como
**proposición simbólica** (inicial o deducida). Si una regla se activó por
un marco sin `HechoSimbolico` asociado, su nodo puede quedar sin aristas de
entrada (ver §5).

## 4. Replay paso a paso (`hasta_ciclo`)

`a_dot(grafo, hasta_ciclo=N)` exporta el grafo recortado a los ciclos `≤ N`:
los hechos iniciales siempre están, y los nodos del ciclo exacto `N` se
resaltan con borde grueso (`penwidth=3.0`). Es la base del replay ciclo a
ciclo (`sbc --paso-a-paso`, comando `paso` del REPL).

```python
from motor_sbc import AgenteSBC
from motor_sbc.grafos import a_dot

agente = AgenteSBC()
agente.cargar_caso(1)
grafo = agente.consultar()["grafos"]["inferencia"]

print(a_dot(grafo, hasta_ciclo=1))   # solo el primer disparo: M -> R5 -> N
print(a_dot(grafo))                  # grafo completo
```

```text
digraph "Caso 1 - ciclo 1" {
  rankdir=LR;
  ...
  "M" [shape=box, fillcolor="#b7f5c8", ...];
  "W" [shape=box, fillcolor="#b7f5c8", ...];
  "R5" [shape=diamond, fillcolor="#ffc9a3", penwidth=3.0, label="R5 (ciclo 1)"];
  "N" [shape=ellipse, fillcolor="#ffe08a", penwidth=3.0, label="N: Ofrecer menú caliente (sopas)"];
  "M" -> "R5" [style=solid];
  "R5" -> "N" [label="1", style=solid];
}
```

## 5. Limitación conocida: reglas con `OR` (R1, R17)

Dos reglas tienen premisa disyuntiva en la formalización: **R1**
(`A ∨ B → C ∧ D`) y **R17** (`AJ ∨ AA → AK`). Para ellas se dibuja una
arista `or` (línea discontinua) por cada disyunto que esté presente como
proposición simbólica.

La instrumentación del motor registra *que* la regla se disparó, pero no
*qué disyunto* la activó. Consecuencias:

* Si ambos disyuntos están presentes, el grafo muestra las dos aristas
  `or` aunque una sola haya bastado: se ve la **premisa formal completa**,
  no la activación real.
* Si la regla se activó por un **marco** y no por un `HechoSimbolico`
  (caso típico: R1 en el Caso 3, que dispara por `Contexto(dia="domingo")`
  sin que exista el simbólico `B`), el grafo muestra el nodo de la regla
  **sin aristas de premisa**, solo sus conclusiones. El lector debe
  interpretarlo como "activada por evidencia de marco", no como un error.

```text
Caso 3 — el nodo R1 aparece sin aristas entrantes:
  "R1" [shape=diamond, ..., label="R1 (ciclo 1)"];
  "R1" -> "C" [label="1", style=solid];
  "R1" -> "D" [label="1", style=solid];
  # no hay "A" -> "R1" ni "B" -> "R1": la activación fue por el marco
```

## 6. Exportación a DOT, PNG y SVG

Desde Python:

```python
from motor_sbc.grafos import a_dot

dot = a_dot(grafo, titulo="Consulta del día")
with open("consulta.dot", "w") as f:
    f.write(dot)
```

Desde la consola (`sbc --grafo ruta`, comando `grafo ruta` del REPL):

```bash
sbc --caso 1 --grafo caso1.dot    # lenguaje DOT (sin dependencias extra)
sbc --caso 1 --grafo caso1.png    # render PNG (requiere `dot` de Graphviz)
sbc --caso 1 --grafo caso1.svg    # render SVG (ídem)
```

`--grafo` exporta **ambos** grafos: el de inferencia a `ruta` y el de
decisiones a la misma ruta con sufijo `.decisiones`
(`caso1.dot` → `caso1.decisiones.dot`). Para exportar solo el de
decisiones a otra ruta existe `--grafo-decisiones ruta`. En el REPL,
`grafo` sin ruta imprime el DOT de ambos por pantalla en vez de exportar.

El `.dot` se genera siempre. Para `.png`/`.svg` hace falta el binario
`dot` de Graphviz instalado en el sistema (`apt install graphviz`,
`brew install graphviz`); si no está disponible, la exportación cae a
`.dot`. También se puede renderizar a mano:

```bash
dot -Tpng caso1.dot -o caso1.png
```

## 7. Ejemplo completo: grafo de inferencia del Caso 1

Resultado real de `a_dot()` sobre `{"M", "W"}` (ver [doc 04](04_casos_de_uso_y_trazabilidad.md)):

```dot
digraph "Grafo de inferencia - Caso 1" {
  rankdir=LR;
  graph [fontname="Helvetica", bgcolor="transparent"];
  node [fontname="Helvetica", fontsize=10, style=filled];
  edge [fontname="Helvetica", fontsize=9];
  "M" [shape=box, fillcolor="#b7f5c8", fontcolor="black", penwidth=1.0, label="M: Temperatura es frío"];
  "W" [shape=box, fillcolor="#b7f5c8", fontcolor="black", penwidth=1.0, label="W: Tipo de cliente es Familia"];
  "R5" [shape=diamond, fillcolor="#ffc9a3", fontcolor="black", penwidth=1.0, label="R5 (ciclo 1)"];
  "N" [shape=ellipse, fillcolor="#ffe08a", fontcolor="black", penwidth=1.0, label="N: Ofrecer menú caliente (sopas)"];
  "R6" [shape=diamond, fillcolor="#ffc9a3", fontcolor="black", penwidth=1.0, label="R6 (ciclo 2)"];
  "O" [shape=ellipse, fillcolor="#ffe08a", fontcolor="black", penwidth=1.0, label="O: Mantener menú habitual"];
  "P" [shape=ellipse, fillcolor="#ffe08a", fontcolor="black", penwidth=1.0, label="P: Ofrecer sándwiches y pizzas"];
  "R10" [shape=diamond, fillcolor="#ffc9a3", fontcolor="black", penwidth=1.0, label="R10 (ciclo 3)"];
  "X" [shape=ellipse, fillcolor="#bcd4ff", fontcolor="black", penwidth=1.0, label="X: Preferencia es Menú al plato"];
  "M" -> "R5" [style=solid];
  "R5" -> "N" [label="1", style=solid];
  "M" -> "R6" [style=solid];
  "R6" -> "O" [label="2", style=solid];
  "R6" -> "P" [label="2", style=solid];
  "W" -> "R10" [style=solid];
  "R10" -> "X" [label="3", style=solid];
}
```

Lectura: los hechos iniciales `M` y `W` (verde) activan `R5`, `R6` y `R10`
en ese orden; cada regla (naranja) deduce sus conclusiones, con `N`, `O`,
`P` como acciones (amarillo) y `X` como deducida no-acción (azul).

## 8. Fuente de verdad y tests

La tabla `REGLAS_FORMAL` de `grafos.py` es la representación
machine-readable de premisas, conclusiones y conector de las 30 reglas. Los
tests `backend/tests/test_grafos.py` la cruzan contra el comportamiento real
del motor (`test_consistencia_tabla_formal_con_motor`) para detectar
desincronización entre la tabla y la base de reglas — ver
[doc 03](03_base_de_reglas.md) para la versión legible.
