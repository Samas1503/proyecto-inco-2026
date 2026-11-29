"""
Grafos de inferencia y de decisión del motor_sbc.

Dos lecturas de la traza de una consulta:

- **Grafo de inferencia**: la traza cronológica completa — hechos iniciales,
  reglas disparadas en orden de ciclo y proposiciones deducidas.
- **Grafo de decisiones**: la justificación invertida — solo los nodos que
  están en el camino causal hacia las proposiciones de acción (las
  recomendaciones al usuario).

La tabla REGLAS_FORMAL es la fuente machine-readable de las premisas y
conclusiones de las 30 reglas; `test_grafos.py` la cruza contra el
comportamiento real del motor para detectar desincronización.

Los grafos se representan como dicts {"nodos": [...], "aristas": [...]}
serializables a JSON, y pueden exportarse a DOT con `a_dot`. El parámetro
`hasta_ciclo` de `a_dot` permite la reproducción paso a paso (replay) de la
inferencia.
"""

from .marcos import DICCIONARIO_PROPOSICIONES

REGLAS_ALERTA = (27, 28)

# Tabla formal canónica R1-R30: premisas (códigos), conclusiones y conector.
# Fuente: docs/03_base_de_reglas.md e informe final (sección 5.4).
REGLAS_FORMAL = {
    1:  {"premisas": ("A", "B"),        "conclusiones": ("C", "D"),  "conector": "or"},
    2:  {"premisas": ("E",),            "conclusiones": ("F",),      "conector": "and"},
    3:  {"premisas": ("E",),            "conclusiones": ("G", "H"),  "conector": "and"},
    4:  {"premisas": ("I", "J"),        "conclusiones": ("K", "L"),  "conector": "and"},
    5:  {"premisas": ("M",),            "conclusiones": ("N",),      "conector": "and"},
    6:  {"premisas": ("M",),            "conclusiones": ("O", "P"),  "conector": "and"},
    7:  {"premisas": ("Q", "R", "S"),   "conclusiones": ("T",),      "conector": "and"},
    8:  {"premisas": ("T",),            "conclusiones": ("U",),      "conector": "and"},
    9:  {"premisas": ("T",),            "conclusiones": ("V",),      "conector": "and"},
    10: {"premisas": ("W",),            "conclusiones": ("X",),      "conector": "and"},
    11: {"premisas": ("Y",),            "conclusiones": ("Z",),      "conector": "and"},
    12: {"premisas": ("AA",),           "conclusiones": ("AB",),     "conector": "and"},
    13: {"premisas": ("AC",),           "conclusiones": ("AD",),     "conector": "and"},
    14: {"premisas": ("AE",),           "conclusiones": ("AF",),     "conector": "and"},
    15: {"premisas": ("AE",),           "conclusiones": ("AG",),     "conector": "and"},
    16: {"premisas": ("AH",),           "conclusiones": ("AI",),     "conector": "and"},
    17: {"premisas": ("AJ", "AA"),      "conclusiones": ("AK",),     "conector": "or"},
    18: {"premisas": ("AL", "AM"),      "conclusiones": ("AN",),     "conector": "and"},
    19: {"premisas": ("AO",),           "conclusiones": ("AP",),     "conector": "and"},
    20: {"premisas": ("AQ",),           "conclusiones": ("AR",),     "conector": "and"},
    21: {"premisas": ("AS",),           "conclusiones": ("AT",),     "conector": "and"},
    22: {"premisas": ("AU",),           "conclusiones": ("AV", "AW"),"conector": "and"},
    23: {"premisas": ("AW",),           "conclusiones": ("AX",),     "conector": "and"},
    24: {"premisas": ("AY",),           "conclusiones": ("AZ",),     "conector": "and"},
    25: {"premisas": ("BA",),           "conclusiones": ("BB",),     "conector": "and"},
    26: {"premisas": ("BC", "BD"),      "conclusiones": ("BE",),     "conector": "and"},
    27: {"premisas": ("BC", "BF", "BG"),"conclusiones": ("BH",),     "conector": "and"},
    28: {"premisas": ("BI",),           "conclusiones": ("BJ",),     "conector": "and"},
    29: {"premisas": ("BK",),           "conclusiones": ("BL",),     "conector": "and"},
    30: {"premisas": ("BM",),           "conclusiones": ("BN",),     "conector": "and"},
}


def descripcion(codigo):
    return DICCIONARIO_PROPOSICIONES.get(codigo, {}).get("desc", codigo)


def es_accion(codigo):
    return DICCIONARIO_PROPOSICIONES.get(codigo, {}).get("categoria") == "Accion"


def construir_grafo_inferencia(iniciales, traza):
    """Grafo cronológico de la consulta.

    iniciales: lista de códigos simbólicos de la memoria inicial.
    traza: lista de pasos de explicación (cada uno con 'regla' y 'deduce')
           en orden de disparo, tal como la devuelve AgenteSBC/ESTADO.traza.
    """
    nodos, aristas = {}, []
    presentes = set(iniciales)

    for codigo in iniciales:
        nodos[codigo] = {"id": codigo, "tipo": "inicial",
                         "etiqueta": f"{codigo}: {descripcion(codigo)}", "ciclo": 0}

    for ciclo, paso in enumerate(traza, start=1):
        regla = paso["regla"]
        if isinstance(regla, int):
            rid = f"R{regla}"
            etiqueta = rid
            formal = REGLAS_FORMAL.get(
                regla, {"premisas": (),
                        "conclusiones": tuple(paso.get("deduce", ())),
                        "conector": "and"})
            alerta = regla in REGLAS_ALERTA
        else:
            # Regla custom: la traza viaja con regla="C<id>", etiqueta
            # "R_C<id>" y sus antecedentes para dibujar las aristas.
            rid = str(regla)
            etiqueta = paso.get("etiqueta") or rid
            formal = {"premisas": tuple(paso.get("antecedentes", ())),
                      "conclusiones": tuple(paso.get("deduce", ())),
                      "conector": "and"}
            alerta = False
        nodos[rid] = {"id": rid, "tipo": "regla", "etiqueta": etiqueta,
                      "ciclo": ciclo, "alerta": alerta}
        if not isinstance(regla, int):
            nodos[rid]["custom"] = True
        estilo = "or" if formal["conector"] == "or" else "premisa"
        for premisa in formal["premisas"]:
            if premisa in presentes or premisa in iniciales or any(premisa in t.get("deduce", ()) for t in traza):
                aristas.append({"origen": premisa, "destino": rid, "tipo": estilo, "ciclo": ciclo})
        for conclusion in formal["conclusiones"]:
            aristas.append({"origen": rid, "destino": conclusion, "tipo": "conclusion", "ciclo": ciclo})
            if conclusion not in nodos:
                nodos[conclusion] = {
                    "id": conclusion,
                    "tipo": "accion" if es_accion(conclusion) else "deducida",
                    "etiqueta": f"{conclusion}: {descripcion(conclusion)}",
                    "ciclo": ciclo,
                }
            presentes.add(conclusion)

    return {"nodos": list(nodos.values()), "aristas": aristas}


def construir_grafo_decisiones(iniciales, traza):
    """Subgrafo de justificación: solo nodos en caminos hacia acciones deducidas."""
    grafo = construir_grafo_inferencia(iniciales, traza)
    acciones = {n["id"] for n in grafo["nodos"] if n["tipo"] == "accion"}
    if not acciones:
        return {"nodos": [], "aristas": []}

    # BFS hacia atrás desde las acciones: acción <- regla <- premisas.
    incluir = set(acciones)
    cola = list(acciones)
    while cola:
        actual = cola.pop()
        for arista in grafo["aristas"]:
            if arista["destino"] == actual and arista["origen"] not in incluir:
                incluir.add(arista["origen"])
                cola.append(arista["origen"])

    nodos = [n for n in grafo["nodos"] if n["id"] in incluir]
    aristas = [a for a in grafo["aristas"] if a["origen"] in incluir and a["destino"] in incluir]
    return {"nodos": nodos, "aristas": aristas}


def construir_grafos(iniciales, traza):
    """Construye ambos grafos para una consulta. Punto de entrada único."""
    return {
        "inferencia": construir_grafo_inferencia(iniciales, traza),
        "decisiones": construir_grafo_decisiones(iniciales, traza),
    }


# Paleta "node-editor" oscura, alineada con la vista interactiva del
# frontend (streamlit-agraph): tarjetas oscuras con borde de color por tipo.
_COLOR_BORDE_TIPO = {
    "inicial":  "#2DD4BF",   # teal
    "deducida": "#60A5FA",   # azul
    "accion":   "#FBBF24",   # dorado
    "regla":    "#A78BFA",   # violeta
}
_COLOR_BORDE_ALERTA = "#F43F5E"      # rosa/rojo para reglas de alerta
_COLOR_RELLENO = "#1E1B33"           # tarjeta oscura
_COLOR_RELLENO_ACTUAL = "#2A2450"    # nodo del ciclo actual (replay)
_COLOR_TEXTO = "#EDEBFF"
_COLOR_ARISTA = "#5B8DEF"            # azul brillante
_COLOR_ARISTA_TEXTO = "#A9A3D8"      # etiqueta con el número de ciclo


def a_dot(grafo, hasta_ciclo=None, titulo="Grafo de inferencia"):
    """Exporta el grafo a lenguaje DOT.

    hasta_ciclo: si se indica, solo incluye reglas/deducciones de ciclos
    menores o iguales (reproducción paso a paso de la inferencia); los
    nodos del ciclo exacto se resaltan.

    Estética oscura tipo node-editor: bgcolor transparente (el lienzo lo
    aporta el tema de la app), nodos como tarjetas redondeadas oscuras con
    borde coloreado por tipo, aristas azul brillante de grosor 2.
    """
    def visible(n):
        if hasta_ciclo is None or n["tipo"] == "inicial":
            return True
        return (n.get("ciclo") or 0) <= hasta_ciclo

    nodos = [n for n in grafo["nodos"] if visible(n)]
    ids = {n["id"] for n in nodos}
    aristas = [a for a in grafo["aristas"]
               if a["origen"] in ids and a["destino"] in ids
               and (hasta_ciclo is None or a["ciclo"] <= hasta_ciclo)]

    lineas = [
        f'digraph "{titulo}" {{',
        "  rankdir=LR;",
        '  graph [fontname="Helvetica", bgcolor="transparent"];',
        '  node [fontname="Helvetica", fontsize=10, shape=box, '
        'style="rounded,filled", margin="0.14,0.09"];',
        f'  edge [fontname="Helvetica", fontsize=9, color="{_COLOR_ARISTA}", '
        f'fontcolor="{_COLOR_ARISTA_TEXTO}", penwidth=2.0, arrowsize=0.8];',
    ]
    for n in nodos:
        borde = _COLOR_BORDE_TIPO.get(n["tipo"], "#8B85B8")
        relleno = _COLOR_RELLENO
        actual = hasta_ciclo is not None and n.get("ciclo") == hasta_ciclo and n["tipo"] != "inicial"
        if actual:
            penwidth = "3.0"
            relleno = _COLOR_RELLENO_ACTUAL
        else:
            penwidth = "1.4"
        if n["tipo"] == "regla" and n.get("alerta"):
            borde = _COLOR_BORDE_ALERTA
        etiqueta = n["etiqueta"].replace('"', "'")
        if n["tipo"] == "regla" and n.get("ciclo"):
            etiqueta = f'{etiqueta} (ciclo {n["ciclo"]})'
        lineas.append(f'  "{n["id"]}" [fillcolor="{relleno}", color="{borde}", '
                      f'fontcolor="{_COLOR_TEXTO}", penwidth={penwidth}, label="{etiqueta}"];')
    for a in aristas:
        estilo = "dashed" if a["tipo"] == "or" else "solid"
        label = f' [label="{a["ciclo"]}", style={estilo}]' if a["tipo"] == "conclusion" else f" [style={estilo}]"
        lineas.append(f'  "{a["origen"]}" -> "{a["destino"]}"{label};')
    lineas.append("}")
    return "\n".join(lineas)
