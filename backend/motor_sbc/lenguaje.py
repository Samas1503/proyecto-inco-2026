"""
Interpretación de consultas en lenguaje natural para el SBC.

Convierte texto libre en español ("hoy hace frío y vienen familias con
niños") en proposiciones simbólicas del diccionario canónico (M, W), que
son las entradas que el motor de inferencia encadena hacia adelante.

No es un modelo de lenguaje: es un scanner determinista por coincidencia
de frases curadas sobre el dominio (greedy longest-match), con detección
simple de negación. La transparencia es deliberada — el sistema siempre
informa qué hechos reconoció y cuáles descartó por negación, para que el
usuario pueda corregir la consulta. Ver docs/08_manual_del_agente.md.

Decisiones de diseño:

- Las frases de una misma posición compiten por longitud: "domingo por la
  tarde" (BF) gana sobre "domingo" (B) cuando el texto dice ambas cosas.
- IMPLICACIONES expande hechos que se desprenden trivialmente: si es
  "domingo por la tarde" también es domingo (BF -> B), reproduciendo lo
  que el marco de contexto hace en los casos formales.
- Los negadores ("no", "sin", "nunca", "jamás") en una ventana de 3
  palabras antes de la frase la invalidan: "no hace frío" NO carga M.
  Se reportan aparte en "negados" para que el usuario lo vea.
- Palabras no reconocidas se ignoran (el lenguaje natural está lleno de
  relleno); si ninguna frase matchea, el resultado llega vacío y cada
  interfaz decide cómo advertirlo.
"""

import re
import unicodedata

from .marcos import DICCIONARIO_PROPOSICIONES

# ---------------------------------------------------------------------------
# Tabla curada de frases -> código de proposición.
# Las claves van normalizadas (minúsculas, sin tildes, espacios simples).
# Cubre las proposiciones de ENTRADA del sistema (contexto, productos,
# crisis); las conclusiones las deduce el motor, no hace falta afirmarlas.
# ---------------------------------------------------------------------------
FRASES = {
    # --- contexto temporal ---
    "fin de semana": "A", "finde": "A", "fin de semana largo": "A",
    "domingo": "B", "es domingo": "B",
    "domingo por la tarde": "BF", "tarde del domingo": "BF",
    "domingo a la tarde": "BF", "domingo de tarde": "BF",
    "domingo tarde": "BF",
    # --- eventos ---
    "partido": "E", "boca": "E", "river": "E", "boca river": "E",
    "clasico": "E", "superclasico": "E", "hay partido": "E",
    "desfile": "I", "desfile 23": "I", "23 de agosto": "I",
    "competencia alta": "J", "mucha competencia": "J",
    "competencia esta alta": "J", "competencia es alta": "J",
    # --- clima y fecha ---
    "frio": "M", "fria": "M", "hace frio": "M", "dia frio": "M",
    "temperatura fria": "M", "esta frio": "M",
    "quincena": "Q", "cobro": "Q", "cobraron": "Q", "fecha de cobro": "Q",
    "fin de mes": "Q", "fines de mes": "Q", "fin del mes": "Q",
    "recien cobrado": "Q", "cobro el sueldo": "Q", "sueldo": "Q",
    "dia de pago": "Q", "pago": "Q",
    "soleado": "R", "sol": "R", "hace sol": "R", "dia soleado": "R",
    "calor": "R", "hace calor": "R",
    # --- clientes y reservas ---
    "familia": "W", "familias": "W", "vienen familias": "W",
    "familias con ninos": "W", "clientes familias": "W",
    "joven": "Y", "jovenes": "Y", "grupo de jovenes": "Y",
    "grupos grandes": "S", "grupo grande": "S", "grupos": "S",
    "reservas grandes": "S", "reservas de grupos grandes": "S",
    # --- productos e insumos ---
    "cerveza": "AA", "cervezas": "AA",
    "pizza": "AC", "pizzas": "AC", "prepizza": "AC", "pre-pizza": "AC",
    "queso": "AC", "jamon": "AC", "pizza y aderezos": "AC",
    "compra diaria": "AE",
    "hielo": "AJ",
    "bebida": "AO", "bebidas": "AO", "gaseosa": "AO", "vino": "AO",
    "bebida blanca": "AO", "bebidas generales": "AO",
    "mercaderia nueva": "AQ", "llega mercaderia": "BA",
    "llego mercaderia": "BA", "mercaderia": "BA",
    "carne": "AU", "carnes": "AU",
    "comanda de carne": "AY", "comanda carne": "AY",
    "pedido de carne": "AY", "entra comanda": "AY",
    "comida diaria": "AS",
    # --- operación ---
    "duena no esta": "AH", "no esta la duena": "AH",
    "la duena no esta": "AH", "ausente la duena": "AH",
    # --- crisis y stock ---
    "falta": "BC", "faltante": "BC", "quiebre": "BC",
    "quiebre de stock": "BC", "quiebre stock": "BC", "sin stock": "BC",
    "me quede sin": "BC",
    "no tengo": "BC", "critico": "BC", "momento critico": "BC",
    "falta insumo": "BC", "faltan insumos": "BC",
    "negocios abiertos": "BD", "cercanos abiertos": "BD",
    "negocios cercanos abiertos": "BD", "almacen abierto": "BD",
    "carnicerias cerradas": "BG", "carniceria cerrada": "BG",
    "cerradas las carnicerias": "BG", "carnicerias estan cerradas": "BG",
    "carne oscura": "BI", "color oscuro": "BI", "carne marron": "BI",
    "carne fea": "BI", "carne esta oscura": "BI", "carne esta marron": "BI",
    "carne se ve oscura": "BI", "carne esta fea": "BI",
    "se ve oscura": "BI", "esta oscura": "BI",
    "aumento carne": "BK", "aumenta carne": "BK", "subio la carne": "BK",
    "subio carne": "BK", "aumento el costo de carne": "BK",
    "aumento bebida": "BM", "aumenta bebida": "BM",
    "subio la bebida": "BM", "subio bebida": "BM",
}

# Hechos que se desprenden trivialmente de otros (el usuario no los nombra
# pero el motor los necesita; reproduce lo que hace el marco de contexto).
IMPLICACIONES = {
    "BF": ["B"],   # domingo por la tarde implica que el día es domingo
}

NEGADORES = {"no", "sin", "nunca", "jamas"}
VENTANA_NEGACION = 3   # palabras antes de la frase donde un negador la invalida

_PUNTUACION = re.compile(r"[^\w\s]", re.UNICODE)


def normalizar(texto):
    """Minúsculas, sin tildes, espacios colapsados."""
    texto = texto.strip().lower().replace("_", " ")
    texto = "".join(c for c in unicodedata.normalize("NFD", texto)
                    if unicodedata.category(c) != "Mn")
    return " ".join(texto.split())


def tokenizar(texto):
    """Normaliza y parte en palabras, descartando puntuación."""
    return normalizar(_PUNTUACION.sub(" ", texto)).split()


def resolver_codigo(entrada):
    """Resuelve un código formal ("M", "bc") o una frase exacta a código.

    Es la resolución de UNA entrada discreta (uso CLI/REPL); para texto
    libre usar parsear(). Devuelve None si no reconoce.
    """
    codigo = entrada.strip().upper()
    if codigo in DICCIONARIO_PROPOSICIONES:
        return codigo
    return FRASES.get(normalizar(entrada))


# Palabras de relleno: se eliminan tanto del texto como de las frases antes
# de matchear, de modo que "estamos a fin de mes" equivale a "fin de mes" y
# "la competencia está alta" a "competencia alta". NUNCA incluir negadores
# ("no", "sin") ni verbos que forman parte de frases clave ("tengo").
RELLENO = {
    "el", "la", "los", "las", "un", "una", "unos", "unas",
    "de", "del", "en", "y", "o", "a", "al", "por", "para", "con",
    "es", "son", "soy", "eres", "somos", "ser", "esta", "estan", "estoy",
    "estamos", "hoy", "que", "se", "me", "te", "mi", "tu", "su", "lo",
    "hay", "muy", "mas", "hace", "tambien", "ademas", "pero",
}


def _comprimir(tokens):
    """Elimina relleno conservando (token, índice original)."""
    return [(tok, i) for i, tok in enumerate(tokens) if tok not in RELLENO]


# Tabla comprimida: frase sin relleno -> código. Se construye una vez.
# Colisiones entre códigos DISTINTOS serían ambigüedad real y se detectan.
_FRASES_COMPRIMIDAS = {}
for _frase, _codigo in FRASES.items():
    _comp = " ".join(tok for tok, _i in _comprimir(_frase.split()))
    if not _comp:
        continue
    _existente = _FRASES_COMPRIMIDAS.get(_comp)
    if _existente is not None and _existente != _codigo:
        raise RuntimeError(
            f"Colisión de frases comprimidas: '{_frase}' -> {_codigo} "
            f"choca con '{_comp}' -> {_existente}")
    _FRASES_COMPRIMIDAS.setdefault(_comp, _codigo)

# Longitudes de frase comprimida, de mayor a menor, para el greedy
# longest-match.
_LONGITUDES = sorted({len(comp.split()) for comp in _FRASES_COMPRIMIDAS},
                     reverse=True)


def parsear(texto):
    """Interpreta texto libre y devuelve los hechos reconocidos.

    Resultado:
        {
          "codigos":     ["M", "W"],           # en orden de aparición, con implicaciones
          "reconocidos": [{"codigo", "frase", "posicion", "implicado"}],
          "negados":     [{"codigo", "frase", "posicion"}],
        }

    El scanner es greedy longest-match: en cada posición prueba las frases
    de más palabras primero y consume los tokens matcheados, de modo que
    "domingo por la tarde" no dispara también el match corto de "domingo".
    """
    tokens = tokenizar(texto)
    comprimido = _comprimir(tokens)   # [(token, índice_original)]
    solo_tokens = [tok for tok, _i in comprimido]

    # Primera pasada: todos los matches posibles sobre el flujo COMPRIMIDO,
    # sin consumir tokens. El índice de cada match se guarda en ambos
    # espacios: comprimido (para solapamiento) y original (para negación y
    # para reportar la frase superficial que vio el usuario).
    candidatos = []
    for i in range(len(solo_tokens)):
        for longitud in _LONGITUDES:
            if longitud > len(solo_tokens) - i:
                continue
            comp = " ".join(solo_tokens[i:i + longitud])
            codigo = _FRASES_COMPRIMIDAS.get(comp)
            if codigo:
                orig_inicio = comprimido[i][1]
                orig_fin = comprimido[i + longitud - 1][1] + 1
                candidatos.append({
                    "codigo": codigo,
                    "frase": " ".join(tokens[orig_inicio:orig_fin]),
                    "inicio": i, "fin": i + longitud,           # espacio comprimido
                    "orig_inicio": orig_inicio, "orig_fin": orig_fin,
                })

    # Selección global: gana la frase MÁS LARGA aunque empiece después
    # ("domingo por la tarde" len 4 le gana a "es domingo" len 2, evitando
    # que un match corto robado en una posición anterior rompa uno largo).
    # A igual longitud, gana la que aparece primero en el texto.
    candidatos.sort(key=lambda m: (-(m["fin"] - m["inicio"]), m["inicio"]))
    aceptados = []
    ocupadas = set()          # índices comprimidos (solapamiento de matches)
    ocupadas_orig = set()     # índices originales (exclusión en ventana de negación)
    for m in candidatos:
        span = set(range(m["inicio"], m["fin"]))
        if span & ocupadas:
            continue
        ocupadas |= span
        ocupadas_orig |= set(range(m["orig_inicio"], m["orig_fin"]))
        aceptados.append(m)
    aceptados.sort(key=lambda m: m["orig_inicio"])

    # Segunda pasada: negación. Un negador invalida la frase si está en la
    # ventana previa Y no fue consumido por otro match ("no tengo carne":
    # el "no" pertenece al match de crisis, no niega a "carne").
    reconocidos, negados = [], []
    for m in aceptados:
        inicio = m["orig_inicio"]
        # ventana en tokens ORIGINALES, excluyendo los consumidos por matches
        # ("no tengo carne": el "no" pertenece al match de crisis y no niega
        # a "carne")
        ventana = [tokens[j] for j in range(max(0, inicio - VENTANA_NEGACION), inicio)
                   if j not in ocupadas_orig]
        entrada = {"codigo": m["codigo"], "frase": m["frase"], "posicion": inicio}
        if any(palabra in NEGADORES for palabra in ventana):
            negados.append(entrada)
        else:
            entrada["implicado"] = False
            reconocidos.append(entrada)

    # Expansión por implicaciones triviales (BF -> B), al final de la lista.
    presentes = {e["codigo"] for e in reconocidos}
    for entrada in list(reconocidos):
        for extra in IMPLICACIONES.get(entrada["codigo"], []):
            if extra not in presentes:
                presentes.add(extra)
                reconocidos.append({
                    "codigo": extra,
                    "frase": f"(implicado por {entrada['frase']})",
                    "posicion": entrada["posicion"],
                    "implicado": True,
                })

    vistos, codigos, reconocidos_unicos = set(), [], []
    for entrada in reconocidos:
        if entrada["codigo"] not in vistos:
            vistos.add(entrada["codigo"])
            codigos.append(entrada["codigo"])
            reconocidos_unicos.append(entrada)
    negados_unicos = []
    vistos_neg = set()
    for entrada in negados:
        if entrada["codigo"] not in vistos_neg:
            vistos_neg.add(entrada["codigo"])
            negados_unicos.append(entrada)
    return {"codigos": codigos, "reconocidos": reconocidos_unicos,
            "negados": negados_unicos}


def describir(codigo):
    """Descripción canónica de una proposición, o el código si no existe."""
    meta = DICCIONARIO_PROPOSICIONES.get(codigo)
    return meta["desc"] if meta else codigo
