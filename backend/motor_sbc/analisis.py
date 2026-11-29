"""
Análisis estático de reglas candidatas y simulación de impacto.

Servicio del ciclo de edición interactiva de la base de conocimiento
(reglas custom): antes de persistir una regla nueva, `analizar_regla`
la contrasta con la base formal (REGLAS_FORMAL, R1..R30) y responde tres
preguntas que un experto de dominio haría:

  1. ¿Es bien formada?        -> ``errores`` (duros, bloquean el alta)
  2. ¿Se pelea con lo que ya hay o es redundante?
                              -> ``contradicciones`` y ``solapamientos``
  3. ¿Cambia algo en la práctica?
                              -> ``impacto`` (simulación comparativa)

Modelo del mini-motor de simulación
-----------------------------------
La simulación NO usa Experta: corre un encadenador booleano puro sobre
REGLAS_FORMAL (AND/OR de premisas hasta punto fijo, cada regla dispara
una sola vez). Es deliberadamente simple y rápido: permite simular ~500
escenarios en milisegundos y es reproducible.

Fidelidad respecto del motor real (verificada contra test_casos.py):
- Canal de consulta real = hechos simbólicos por código (cargar_hechos /
  cargar_texto declaran ``HechoSimbolico(codigo=...)``); cada regla
  experta matchea el código vía sus alternativas OR, así que el modelo
  proposicional por códigos es exacto para ese canal.
- Los loaders de casos formales además declaran marcos semánticos
  (p. ej. ``Contexto(dia="domingo")`` sin código B): el mini-motor no
  modela ranuras de marco; se compensa expandiendo las implicaciones
  triviales de ``lenguaje.IMPLICACIONES`` (BF -> B), con lo que el caso 3
  reproduce su traza documentada [R1, R27]. Limitación honesta: una
  consulta por códigos crudos [BC, BF, BG] vía ``/consultar`` NO dispara
  R1 en el motor real (falta el marco con dia="domingo"); la simulación
  sí lo hace por la expansión semántica — es la lectura "semántica" del
  escenario, no la del canal crudo.
- Guardas NOT de Experta: cada regla lleva ``NOT(HechoSimbolico(...))``
  sobre sus conclusiones para no repetirse. El mini-motor reproduce la
  guarda con ``_GUARDAS``: la regla solo dispara si TODAS sus
  proposiciones de guarda están ausentes (es la semántica real del AND
  de NOTs de cada @Rule; R22 es la excepción: guarda solo AV y declara
  AW extra para romper el deadlock de la cadena de la carne, docs/06§5).
- Salience: se ignora. En un sistema monótono (nada se retracta) el
  orden de disparo no cambia la memoria final, solo la traza.

Tablas curadas de dominio
-------------------------
EXCLUSIONES_MUTUAS: pares que NO pueden ser ciertos a la vez porque son
valores distintos de una misma ranura monovaluada del marco (el "día",
"el evento", "el tipo de cliente", "el producto en cuestión"...). Un
antecedente que los combina es insatisfacible por definición del dominio.

OPOSICIONES: pares de ACCIONES contradictorias — recomendar ambas a la
vez es un conflicto operativo aunque el motor las deduzca felizmente.
El patrón canónico es el deadlock documentado R26/R27: mandar a comprar
de urgencia (BE) y dar de baja el producto (BH) se co-disparan con
BC+BD+BF+BG y el sistema recomienda las dos (docs/06§6).

Decisiones deliberadas (NO son mutex ni opuestas):
- G/H ("comprar gradual" / "no de golpe"), N/O/P (menú caliente + habitual
  + sándwiches) y U/V (más destilados / menos vegetales) se concluyen
  JUNTOS desde la misma regla o familia: son compatibles por diseño.
- AB/AD son prioridades por producto (cerveza muy rápida, pizza rápida):
  coexisten en una consulta multi-insumo.
- A y B (fin de semana / domingo) no se excluyen: domingo ES fin de
  semana; R1 usa OR justamente porque son valores alternativos del día.
- BD/BG (cercanos abiertos / carnicerías cerradas) deben coexistir: el
  deadlock R26/R27 requiere ambos a la vez.
- AE/AQ/BA son eventos operativos que pueden coincidir en el día (la
  compra diaria y la llegada de mercadería no se contradicen).
"""

from itertools import combinations

from .grafos import REGLAS_FORMAL
from .lenguaje import IMPLICACIONES, describir
from .marcos import DICCIONARIO_PROPOSICIONES
from .preguntas import proposiciones_de_entrada

# =====================================================================
# 1. TABLAS CURADAS DE DOMINIO (ver docstring del módulo)
# =====================================================================

# Pares mutuamente excluyentes: valores distintos de una misma ranura
# monovaluada. Si ambos aparecen en un antecedente, éste es insatisfacible.
EXCLUSIONES_MUTUAS = frozenset({
    # evento cabeza del día: no puede ser partido Y desfile a la vez
    frozenset({"E", "I"}),
    # tipo de cliente predominante: familia o jóvenes, no ambos
    frozenset({"W", "Y"}),
    # preferencia de consumo (deducible): menú al plato XOR bebidas+sándwiches
    frozenset({"X", "Z"}),
    # producto bajo análisis (ranura 'nombre' monovaluada):
    # cerveza / hielo / carne — "el producto" es uno solo por consulta
    frozenset({"AA", "AJ"}),
    frozenset({"AA", "AU"}),
    frozenset({"AJ", "AU"}),
    # categoría del insumo en cuestión (ranura 'categoria' monovaluada):
    # pizza_y_aderezos / bebidas_generales / perecedero_diario
    frozenset({"AC", "AO"}),
    frozenset({"AC", "AS"}),
    frozenset({"AO", "AS"}),
})

# Pares de acciones contradictorias: ambas deducibles a la vez = conflicto
# operativo. La pareja canónica es BE/BH (deadlock R26/R27, docs/06§6).
OPOSICIONES = frozenset({
    # crisis: reponer de urgencia vs dar de baja el producto (R26 vs R27)
    frozenset({"BE", "BH"}),
    # abastecimiento expansivo vs expectativa de demanda reducida:
    # comprar más / surtir todos los turnos contradice reducir demanda
    frozenset({"C", "K"}),
    frozenset({"D", "K"}),
    # abastecimiento expansivo vs evitar sobrestock
    frozenset({"C", "L"}),
    frozenset({"D", "L"}),
    # planificar más turnos de personal vs expectativa de demanda reducida
    frozenset({"F", "K"}),
    # origen de compra: quedarse con proveedores fijos vs cambiar de proveedor
    frozenset({"AK", "AN"}),
})

# Pares cuya copresencia en memoria es una inconsistencia (opuestos o
# excluyentes): los usa la métrica de conflictos de la simulación.
PARES_CONTRADICTORIOS = EXCLUSIONES_MUTUAS | OPOSICIONES

# Guardas NOT por regla (ver docstring): la regla solo dispara si ninguna
# de estas proposiciones está en memoria. Por defecto = sus conclusiones;
# R22 es la excepción real del motor (guarda solo AV, declara AV y AW).
_GUARDAS = {
    numero: set(regla["conclusiones"]) for numero, regla in REGLAS_FORMAL.items()
}
_GUARDAS[22] = {"AV"}


# =====================================================================
# 2. HELPERS DE DOMINIO
# =====================================================================

def _normalizar_codigos(lista):
    """Normaliza una lista de códigos: upper, sin duplicados, orden de entrada."""
    codigos = []
    for item in lista:
        codigo = str(item).strip().upper()
        if codigo and codigo not in codigos:
            codigos.append(codigo)
    return codigos


def _pares_en(conflicto, conjunto):
    """Pares de la tabla de exclusión/oposición presentes en `conjunto`."""
    conjunto = set(conjunto)
    return sorted(
        (sorted(par) for par in conflicto if par <= conjunto),
        key=lambda par: (par[0], par[1]),
    )


def _compatible(conjunto):
    """True si el conjunto no contiene ningún par mutuamente excluyente."""
    return not _pares_en(EXCLUSIONES_MUTUAS, conjunto)


def _dispara(regla, memoria):
    """Evalúa el trigger de una regla formal sobre la memoria (AND/OR)."""
    premisas = regla["premisas"]
    if regla["conector"] == "or":
        return any(p in memoria for p in premisas)
    return all(p in memoria for p in premisas)


def _expandir_iniciales(iniciales):
    """Agrega las implicaciones triviales de entrada (BF -> B, lenguaje.py)."""
    memoria = set(iniciales)
    cambio = True
    while cambio:
        cambio = False
        for codigo, extras in IMPLICACIONES.items():
            if codigo in memoria:
                for extra in extras:
                    if extra not in memoria:
                        memoria.add(extra)
                        cambio = True
    return memoria


# =====================================================================
# 3. MINI-MOTOR BOOLEANO (ver docstring: fidelidad y limitaciones)
# =====================================================================

def _simular(iniciales, reglas_extra=()):
    """Punto fijo del encadenamiento hacia adelante sobre códigos.

    iniciales: iterable de códigos de entrada del escenario.
    reglas_extra: lista de (id, {premisas, conclusiones, conector})
        adicionales a REGLAS_FORMAL (la candidata, como "C0"). Las extra
        usan la semántica de la post-cadena de agente.py: disparan cuando
        las premisas están y hay AL MENOS un consecuente nuevo que aportar
        (a diferencia de las reglas base, cuya guarda NOT exige todos los
        consecuentes ausentes). Así la simulación es fiel al runtime.

    Devuelve (memoria_final:set, reglas_disparadas:list de ids en orden).
    Cada regla dispara a lo sumo una vez (monotonía + guardas NOT).
    """
    memoria = _expandir_iniciales(iniciales)
    # (rid, premisas, conector, conclusiones, guarda): guarda es el set de
    # proposiciones cuya presencia bloquea el disparo; None significa
    # "dispara si falta algún consecuente" (semántica post-cadena custom).
    reglas = [
        (numero, regla["premisas"], regla["conector"],
         regla["conclusiones"], _GUARDAS[numero])
        for numero, regla in sorted(REGLAS_FORMAL.items())
    ]
    for rid, regla in reglas_extra:
        reglas.append((rid, regla["premisas"], regla["conector"],
                       regla["conclusiones"], None))

    disparadas, vistos = [], set()
    progreso = True
    while progreso:
        progreso = False
        for rid, premisas, conector, conclusiones, guarda in reglas:
            if rid in vistos:
                continue
            if conector == "or":
                trigger = any(p in memoria for p in premisas)
            else:
                trigger = all(p in memoria for p in premisas)
            if not trigger:
                continue
            if guarda is None:
                # post-cadena: dispara si aporta algún consecuente nuevo
                if set(conclusiones) <= memoria:
                    continue
            elif guarda & memoria:
                # guarda NOT de reglas base: exige todos ausentes
                continue
            vistos.add(rid)
            disparadas.append(rid)
            memoria.update(conclusiones)
            progreso = True
    return memoria, disparadas


def _conflicto_en(memoria):
    """True si la memoria final contiene algún par contradictorio."""
    return bool(_pares_en(PARES_CONTRADICTORIOS, memoria))


# =====================================================================
# 4. CORPUS DE ESCENARIOS DE PRUEBA
# =====================================================================

# Iniciales de los tres casos formales (agente.CASOS), replicadas acá para
# no importar el agente (que arrastra Experta) dentro del módulo de
# análisis: son los escenarios documentados de docs/04.
_CASOS_INICIALES = (
    ("M", "W"),           # caso 1: frío + familia
    ("Q", "R", "S"),      # caso 2: quincena + sol + grupos
    ("BC", "BF", "BG"),   # caso 3: crisis domingo por la tarde
)


def _corpus_escenarios():
    """Corpus de simulación:

    (a) cada proposición de ENTRADA individual (las observables que el
        usuario puede afirmar — ver preguntas.proposiciones_de_entrada);
    (b) todo PAR de entradas compatibles (se excluyen pares mutex: serían
        escenarios imposibles por definición del dominio);
    (c) los iniciales de los tres casos formales (algunos son ternas que
        los pares no cubren, p. ej. {Q,R,S} y {BC,BF,BG}).
    """
    entradas = proposiciones_de_entrada()
    escenarios = {frozenset([e]) for e in entradas}
    escenarios.update(
        frozenset(par) for par in combinations(entradas, 2) if _compatible(par)
    )
    escenarios.update(frozenset(caso) for caso in _CASOS_INICIALES)
    return sorted(escenarios, key=lambda e: (len(e), sorted(e)))


# =====================================================================
# 5. ERRORES DUROS, CONTRADICCIONES Y SOLAPAMIENTOS
# =====================================================================

def _errores_duros(antecedentes, consecuentes):
    """Validaciones que bloquean el alta: la regla es inválida, no discutible."""
    errores = []
    if not antecedentes:
        errores.append("la regla no tiene antecedentes (la lista está vacía)")
    if not consecuentes:
        errores.append("la regla no tiene consecuentes (la lista está vacía)")

    for codigo in antecedentes + consecuentes:
        if codigo not in DICCIONARIO_PROPOSICIONES:
            errores.append(f"el código '{codigo}' no existe en el diccionario "
                           "de proposiciones (A..BN)")

    for codigo in consecuentes:
        if codigo in antecedentes:
            errores.append(f"tautología circular: '{codigo}' es antecedente y "
                           "consecuente a la vez")

    for excluyente in _pares_en(EXCLUSIONES_MUTUAS, antecedentes):
        a, b = excluyente
        errores.append(
            f"antecedente insatisfacible: {a} y {b} son mutuamente "
            f"excluyentes ({describir(a)} / {describir(b)}) — nunca pueden "
            "ser ciertos a la vez")
    return errores


def _contradicciones(antecedentes, consecuentes):
    """Conflictos lógicos de la candidata contra la base o contra sí misma.

    Cada entrada: {"tipo", "regla", "explicacion"}; regla es el número de
    la regla existente involucrada o None si el conflicto es interno.
    """
    ante, cons = set(antecedentes), set(consecuentes)
    hallazgos = []

    # --- insatisfacible: el antecedente combina excluyentes de dominio ---
    for par in _pares_en(EXCLUSIONES_MUTUAS, ante):
        hallazgos.append({
            "tipo": "insatisfacible",
            "regla": None,
            "explicacion": (
                f"el antecedente exige {par[0]} y {par[1]} a la vez "
                f"({describir(par[0])} / {describir(par[1])}), que son "
                "mutuamente excluyentes: la regla nunca puede disparar"),
        })

    # --- conclusiones auto-contradictorias (mutex u opuestas entre sí) ---
    for par in _pares_en(PARES_CONTRADICTORIOS, cons):
        hallazgos.append({
            "tipo": "conflicto_acciones",
            "regla": None,
            "explicacion": (
                f"la regla concluye {par[0]} y {par[1]} juntas "
                f"({describir(par[0])} / {describir(par[1])}), que se "
                "contradicen entre sí"),
        })

    # --- la regla contradice su propio antecedente ---
    for par in _pares_en(PARES_CONTRADICTORIOS, ante | cons):
        a, b = par
        if (a in ante) != (b in ante):
            en_ante, en_cons = (a, b) if a in ante else (b, a)
            hallazgos.append({
                "tipo": "conflicto_acciones",
                "regla": None,
                "explicacion": (
                    f"con {en_ante} como antecedente la regla concluye "
                    f"{en_cons}, que lo contradice ({describir(en_ante)} / "
                    f"{describir(en_cons)})"),
            })

    for numero, regla in sorted(REGLAS_FORMAL.items()):
        premisas, conclusiones = set(regla["premisas"]), set(regla["conclusiones"])
        # Co-disparo garantizado: cuando la candidata dispara, la existente
        # también. AND: sus premisas ya están todas entre los antecedentes;
        # OR: al menos un antecedente compartido basta para gatillarla.
        garantizado = (
            premisas <= ante if regla["conector"] == "and"
            else bool(premisas & ante)
        )
        # Pares opuestos con un lado en la candidata y otro en la existente.
        pares_opuestos = [
            par for par in OPOSICIONES
            if len(par) == 2
            and any(c in cons for c in par) and any(c in conclusiones for c in par)
            and not any(c in cons and c in conclusiones for c in par)
        ]
        if not pares_opuestos:
            continue
        detalle = " y ".join(
            f"{p[0]}↔{p[1]} ({describir(p[0])} / {describir(p[1])})"
            for p in sorted(tuple(sorted(par)) for par in pares_opuestos))
        if garantizado:
            hallazgos.append({
                "tipo": "oposicion_directa",
                "regla": numero,
                "explicacion": (
                    f"mismo antecedente (o subsumido) que R{numero} pero con "
                    f"conclusiones opuestas: {detalle}"),
            })
            continue
        # Co-disparo posible (patrón R26/R27): existe un escenario
        # compatible donde ambas disparan y concluyen acciones opuestas.
        posible = (
            _compatible(ante | premisas) if regla["conector"] == "and"
            else any(_compatible(ante | {p}) for p in premisas)
        )
        if posible:
            hallazgos.append({
                "tipo": "conflicto_acciones",
                "regla": numero,
                "explicacion": (
                    f"puede co-disparar con R{numero} (antecedentes "
                    f"compatibles) y concluyen acciones opuestas: {detalle}"),
            })

    # --- ciclo: los consecuentes realimentan los antecedentes vía R1..R30 ---
    ciclo = _detectar_ciclo(antecedentes, consecuentes)
    if ciclo:
        hallazgos.append(ciclo)
    return hallazgos


def _detectar_ciclo(antecedentes, consecuentes):
    """Detecta si los consecuentes derivan (vía R1..R30) algún antecedente.

    Grafo de dependencias prop -> regla -> prop: punto fijo desde los
    consecuentes, con los antecedentes disponibles en memoria (la candidata
    solo dispara cuando están). Si la clausura regenera un antecedente, la
    regla realimenta su propio disparo: con memoria monótona termina, pero
    es casi siempre señal de modelado erróneo.
    """
    ante, cons = set(antecedentes), set(consecuentes)
    alcanzables = set(cons)
    productor = {}          # codigo -> numero de regla que lo produjo
    progreso = True
    while progreso:
        progreso = False
        for numero, regla in sorted(REGLAS_FORMAL.items()):
            if not _dispara(regla, alcanzables | ante):
                continue
            for conclusion in regla["conclusiones"]:
                if conclusion not in alcanzables:
                    alcanzables.add(conclusion)
                    productor.setdefault(conclusion, numero)
                    progreso = True
    regenerados = ante & alcanzables
    if not regenerados:
        return None
    destino = sorted(regenerados)[0]
    cadena = [destino]
    vistos = set()
    actual = destino
    while actual in productor and actual not in vistos:
        vistos.add(actual)
        regla = productor[actual]
        cadena.append(f"R{regla}")
        # seguir por la premisa de esa regla que la cadena derivó
        siguientes = [p for p in REGLAS_FORMAL[regla]["premisas"]
                      if p in alcanzables and p not in vistos and p != actual]
        if not siguientes:
            break
        actual = sorted(siguientes)[0]
        cadena.append(actual)
    return {
        "tipo": "ciclo",
        "regla": productor.get(destino),
        "explicacion": (
            f"ciclo de dependencias: {' -> '.join(cadena)} — el consecuente "
            f"termina regenerando el antecedente {destino}"),
    }


def _solapamientos(antecedentes, consecuentes):
    """Solapamientos estructurales con reglas existentes (informativos).

    - identica: mismo conjunto de premisas (AND) y mismas conclusiones.
    - subsumida: una existente dispara siempre que la candidata y concluye
      al menos lo mismo -> la candidata es redundante.
    - subsume: la candidata dispara siempre que la existente y concluye al
      menos lo mismo -> la existente queda redundante.
    - mismo_consecuente: comparte alguna conclusión (solo informativo).
    """
    ante, cons = set(antecedentes), set(consecuentes)
    hallazgos = []
    for numero, regla in sorted(REGLAS_FORMAL.items()):
        premisas, conclusiones = set(regla["premisas"]), set(regla["conclusiones"])
        if not cons & conclusiones:
            continue
        if regla["conector"] == "and" and premisas == ante and conclusiones == cons:
            hallazgos.append({
                "tipo": "identica", "regla": numero,
                "explicacion": f"idéntica a R{numero}: mismas premisas y "
                               "mismas conclusiones"})
            continue
        # La existente dispara siempre que la candidata: (AND) sus premisas
        # están contenidas en los antecedentes; (OR) comparte alguno.
        existente_cubre = (
            premisas <= ante if regla["conector"] == "and"
            else bool(premisas & ante)
        )
        # La candidata dispara siempre que la existente: (AND) la candidata
        # es subconjunto de las premisas; (OR) solo si es premisa única.
        candidata_cubre = (
            ante <= premisas if regla["conector"] == "and"
            else len(ante) == 1 and ante <= premisas
        )
        if existente_cubre and conclusiones >= cons:
            hallazgos.append({
                "tipo": "subsumida", "regla": numero,
                "explicacion": f"redundante: R{numero} dispara en todos los "
                               "escenarios de la candidata y concluye lo mismo "
                               "o más"})
            continue
        if candidata_cubre and cons >= conclusiones:
            hallazgos.append({
                "tipo": "subsume", "regla": numero,
                "explicacion": f"hace redundante a R{numero}: la candidata "
                               "dispara en todos sus escenarios y concluye lo "
                               "mismo o más"})
            continue
        hallazgos.append({
            "tipo": "mismo_consecuente", "regla": numero,
            "explicacion": f"comparte conclusiones con R{numero}: "
                           + ", ".join(sorted(cons & conclusiones))})
    return hallazgos


# =====================================================================
# 6. SIMULACIÓN DE IMPACTO
# =====================================================================

def _simular_impacto(antecedentes, consecuentes):
    """Corre el corpus con y sin la candidata y compara las memorias.

    "Decisión" = el escenario produce al menos una deducción (dispara al
    menos una regla). "Conflicto" = la memoria final contiene un par
    contradictorio de PARES_CONTRADICTORIOS (acciones opuestas o
    proposiciones excluyentes). Como el sistema es monótono, agregar una
    regla nunca reduce decisiones ni conflictos: solo puede sumar.
    """
    escenarios = _corpus_escenarios()
    candidata = ("C0", {
        "premisas": tuple(antecedentes),
        "conclusiones": tuple(consecuentes),
        "conector": "and",
    })
    metricas = {
        "escenarios_simulados": len(escenarios),
        "decisiones_antes": 0, "decisiones_despues": 0,
        "conflictos_antes": 0, "conflictos_despues": 0,
        "escenarios_nuevos_con_decision": 0,
        "_escenarios_ampliados": 0,     # uso interno para el veredicto
        "nunca_dispara": True,
    }
    for escenario in escenarios:
        mem_antes, disparadas_antes = _simular(escenario)
        mem_despues, disparadas_despues = _simular(escenario, [candidata])
        decide_antes = bool(disparadas_antes)
        decide_despues = bool(disparadas_despues)
        metricas["decisiones_antes"] += decide_antes
        metricas["decisiones_despues"] += decide_despues
        metricas["conflictos_antes"] += _conflicto_en(mem_antes)
        metricas["conflictos_despues"] += _conflicto_en(mem_despues)
        metricas["escenarios_nuevos_con_decision"] += (
            decide_despues and not decide_antes)
        # Crecimiento "limpio": la memoria se amplía SIN quedar en
        # conflicto. Agregar solo deducciones contradictorias no es una
        # mejora real (caso canónico: {BC,BD} -> BH).
        crecio = mem_despues > mem_antes
        if crecio and not _conflicto_en(mem_despues):
            metricas["_escenarios_ampliados"] += 1
        if "C0" in disparadas_despues:
            metricas["nunca_dispara"] = False

    metricas["habilita_reglas"] = [
        numero for numero, regla in sorted(REGLAS_FORMAL.items())
        if set(regla["premisas"]) & set(consecuentes)
    ]
    return metricas


def _veredicto(errores, contradicciones, solapamientos, metricas):
    """Sintetiza veredicto + resumen + razones a partir de todos los hallazgos."""
    if errores:
        return {
            "veredicto": "invalida",
            "resumen": "La regla no es válida: " + errores[0],
            "razones": list(errores),
        }

    tipos = {c["tipo"] for c in contradicciones}
    nuevos = metricas["escenarios_nuevos_con_decision"]
    ampliados = metricas["_escenarios_ampliados"]
    suben_conflictos = (
        metricas["conflictos_despues"] > metricas["conflictos_antes"])

    # Señales de mejora: cubre escenarios antes muertos o agrega
    # deducciones limpias (sin conflicto) en escenarios ya decididos.
    mejora = nuevos > 0 or ampliados > 0
    # Señales de empeora: más conflictos, oposición directa, ciclo o
    # conclusiones auto-contradictorias.
    empeora = (suben_conflictos or "oposicion_directa" in tipos
               or "ciclo" in tipos
               or any(c["regla"] is None for c in contradicciones
                      if c["tipo"] == "conflicto_acciones"))

    if mejora and empeora:
        veredicto = "mixto"
    elif empeora:
        veredicto = "empeora"
    elif mejora:
        veredicto = "mejora"
    else:
        veredicto = "neutro"

    razones = []
    if metricas["nunca_dispara"]:
        razones.append(
            f"nunca se dispara: en los {metricas['escenarios_simulados']} "
            "escenarios simulados no se dan sus antecedentes a la vez")
    if nuevos:
        razones.append(
            f"agrega decisiones en {nuevos} escenario(s) que antes quedaban "
            "sin respuesta del sistema")
    elif ampliados:
        razones.append(
            f"profundiza la inferencia en {ampliados} escenario(s): añade "
            "deducciones donde el sistema ya decidía")
    if suben_conflictos:
        delta = metricas["conflictos_despues"] - metricas["conflictos_antes"]
        razones.append(
            f"introduce conflictos en {delta} escenario(s) nuevo(s): co-dispara "
            "acciones opuestas (el patrón del deadlock R26/R27)")
    for c in contradicciones:
        if c["tipo"] == "insatisfacible":
            continue   # ya está en errores
        prefijo = {"oposicion_directa": "contradicción directa",
                   "conflicto_acciones": "conflicto de acciones",
                   "ciclo": "ciclo"}.get(c["tipo"], c["tipo"])
        donde = f" con R{c['regla']}" if c.get("regla") else ""
        razones.append(f"{prefijo}{donde}: {c['explicacion']}")
    for s in solapamientos:
        if s["tipo"] in ("identica", "subsumida", "subsume"):
            razones.append(s["explicacion"])
    if metricas["habilita_reglas"]:
        habilita = ", ".join(f"R{n}" for n in metricas["habilita_reglas"])
        razones.append(
            f"puede alimentar reglas existentes ({habilita}): sus "
            "conclusiones figuran como premisas de esas reglas")
    if veredicto == "neutro" and not razones:
        razones.append(
            "la regla no cambia ninguna deducción en los escenarios "
            "simulados (redundante o inalcanzable)")

    resumenes = {
        "mejora": "Mejora la base: cubre escenarios sin respuesta o "
                  "profundiza la inferencia sin crear conflictos.",
        "empeora": "Empeora la base: contradice reglas existentes o "
                   "introduce conflictos nuevos.",
        "mixto": "Efecto mixto: aporta cobertura nueva pero también "
                 "introduce conflictos o contradicciones.",
        "neutro": "Neutro: no cambia las decisiones del sistema en los "
                  "escenarios simulados.",
    }
    return {"veredicto": veredicto, "resumen": resumenes[veredicto],
            "razones": razones}


# =====================================================================
# 7. API PÚBLICA
# =====================================================================

def analizar_regla(antecedentes, consecuentes, salience=0):
    """Analiza una regla candidata contra la base formal R1..R30.

    antecedentes/consecuentes: listas de códigos del diccionario (la
    regla custom es AND positiva sobre sus antecedentes). salience se
    acepta por contrato pero no altera el análisis (en inferencia
    monótona el orden no cambia la memoria final; solo ordena el disparo
    relativo de las custom entre sí en runtime).

    Devuelve el dict del contrato:
        errores, contradicciones, solapamientos, valida,
        impacto{veredicto, resumen, escenarios_simulados,
                decisiones_antes, decisiones_despues, conflictos_antes,
                conflictos_despues, escenarios_nuevos_con_decision,
                habilita_reglas, nunca_dispara, razones}
    """
    ante = _normalizar_codigos(antecedentes)
    cons = _normalizar_codigos(consecuentes)
    errores = _errores_duros(ante, cons)

    codigos_validos = all(
        c in DICCIONARIO_PROPOSICIONES for c in ante + cons)
    contradicciones = []
    solapamientos = []
    if codigos_validos:
        contradicciones = _contradicciones(ante, cons)
        solapamientos = _solapamientos(ante, cons)

    metricas = {"escenarios_simulados": 0, "decisiones_antes": 0,
                "decisiones_despues": 0, "conflictos_antes": 0,
                "conflictos_despues": 0, "escenarios_nuevos_con_decision": 0,
                "habilita_reglas": [], "nunca_dispara": True,
                "_escenarios_ampliados": 0}
    if codigos_validos and ante:
        metricas = _simular_impacto(ante, cons)

    sintesis = _veredicto(errores, contradicciones, solapamientos, metricas)
    impacto = {
        "veredicto": sintesis["veredicto"],
        "resumen": sintesis["resumen"],
        "escenarios_simulados": metricas["escenarios_simulados"],
        "decisiones_antes": metricas["decisiones_antes"],
        "decisiones_despues": metricas["decisiones_despues"],
        "conflictos_antes": metricas["conflictos_antes"],
        "conflictos_despues": metricas["conflictos_despues"],
        "escenarios_nuevos_con_decision":
            metricas["escenarios_nuevos_con_decision"],
        "habilita_reglas": metricas["habilita_reglas"],
        "nunca_dispara": metricas["nunca_dispara"],
        "razones": sintesis["razones"],
    }
    return {
        "errores": errores,
        "contradicciones": contradicciones,
        "solapamientos": solapamientos,
        "impacto": impacto,
        "valida": not errores,
    }
