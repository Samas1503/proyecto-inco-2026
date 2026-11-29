"""
Carga interactiva de hechos del día y utilidades de entrada por consola.

Extraído de la interfaz de consola original (Punto 5). Lo consumen el CLI
one-shot (`--interactivo`) y el REPL del paquete motor_sbc.
"""

from .marcos import (
    Contexto, Cliente, Insumo, Proveedor, Operacion,
    DICCIONARIO_PROPOSICIONES, HechoSimbolico,
)

class EntradaTerminada(Exception):
    """Se cerró la entrada estándar (Ctrl+D / fin de archivo)."""


# =====================================================================
# 1. UTILIDADES DE ENTRADA
# =====================================================================
def _leer(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        raise EntradaTerminada()


def preguntar_opcion(pregunta, opciones, defecto=None):
    """
    Muestra una lista numerada y devuelve el valor elegido.
    opciones: lista de (valor, etiqueta). Se acepta el número o el texto.
    Enter elige el valor por defecto (si hay).
    """
    print(f"\n{pregunta}")
    for i, (_, etiqueta) in enumerate(opciones, 1):
        marca = "  (por defecto)" if opciones[i - 1][0] == defecto else ""
        print(f"  {i}) {etiqueta}{marca}")
    while True:
        r = _leer("  > ").lower()
        if r == "" and defecto is not None:
            return defecto
        if r.isdigit() and 1 <= int(r) <= len(opciones):
            return opciones[int(r) - 1][0]
        for valor, etiqueta in opciones:
            if r in (str(valor).lower(), etiqueta.lower()):
                return valor
        print("  Opción no válida, probá de nuevo.")


def preguntar_si_no(pregunta, defecto=None):
    sufijo = {True: " [S/n]", False: " [s/N]", None: " [s/n]"}[defecto]
    while True:
        r = _leer(f"\n{pregunta}{sufijo}: ").lower()
        if r == "" and defecto is not None:
            return defecto
        if r in ("s", "si", "sí", "y", "yes"):
            return True
        if r in ("n", "no"):
            return False
        print("  Respondé con 's' o 'n'.")


# =====================================================================
# 2. CARGA INTERACTIVA DE LOS HECHOS DEL DÍA
# =====================================================================
DIAS = [("lunes", "Lunes"), ("martes", "Martes"), ("miercoles", "Miércoles"),
        ("jueves", "Jueves"), ("viernes", "Viernes"), ("sabado", "Sábado"),
        ("domingo", "Domingo")]


def _con_simbolicos(marcos):
    """
    A partir de los marcos [(Clase, {ranura: valor}), ...] arma la lista de hechos
    a declarar: los marcos + el HechoSimbolico de cada proposición del diccionario
    formal que esos marcos hacen verdadera (igual que hacen los casos 1-3).
    """
    nombre_clase = {"Contexto": Contexto, "Cliente": Cliente, "Insumo": Insumo,
                    "Proveedor": Proveedor, "Operacion": Operacion}
    hechos = [clase(**ranuras) for clase, ranuras in marcos]
    codigos = []
    for clase, ranuras in marcos:
        for codigo, meta in DICCIONARIO_PROPOSICIONES.items():
            if nombre_clase.get(meta["categoria"]) is clase \
                    and meta["ranura"] in ranuras \
                    and ranuras[meta["ranura"]] == meta["valor"] \
                    and codigo not in codigos:
                codigos.append(codigo)
    for codigo in codigos:
        meta = DICCIONARIO_PROPOSICIONES[codigo]
        hechos.append(HechoSimbolico(codigo=codigo, desc=meta["desc"], valor=True))
    return hechos


# Alias público para consumidores externos (por ejemplo, frontend Streamlit).
con_simbolicos = _con_simbolicos


def cargar_interactivo_completo():
    """Hace las preguntas del día y devuelve la lista de hechos iniciales (WM0)."""
    print("\n=== Carga de hechos del día ===")
    print("(Enter acepta la opción por defecto cuando se indica)")
    marcos = []

    # --- Contexto -----------------------------------------------------
    print("\n--- Contexto del día ---")
    dia = preguntar_opcion("¿Qué día es hoy?", DIAS)
    momento = preguntar_opcion("¿En qué momento del día estamos?",
                               [("manana", "Mañana"), ("tarde", "Tarde"), ("noche", "Noche")],
                               defecto="tarde")
    temperatura = preguntar_opcion("¿Cómo está la temperatura?",
                                   [("frio", "Frío"), ("templado", "Templado"), ("calido", "Cálido")],
                                   defecto="templado")
    clima = preguntar_opcion("¿Cómo está el clima?",
                             [("soleado", "Soleado"), ("nublado", "Nublado"), ("lluvioso", "Lluvioso")],
                             defecto="nublado")
    quincena = preguntar_si_no("¿Es quincena / semana de cobro?", defecto=False)
    evento = preguntar_opcion("¿Hay algún evento hoy?",
                              [("ninguno", "Ninguno"), ("boca_river", "Partido Boca/River"),
                               ("desfile_23_agosto", "Desfile del 23 de Agosto")],
                              defecto="ninguno")
    competencia = preguntar_opcion("¿Cómo está la competencia?",
                                   [("normal", "Normal"), ("alta", "Alta"), ("baja", "Baja")],
                                   defecto="normal")

    # horario_critico se deriva de día + momento (lo necesita la regla R27).
    horario = "domingo_tarde" if (dia == "domingo" and momento == "tarde") else "ninguno"
    marcos.append((Contexto, dict(dia=dia, momento=momento, horario_critico=horario,
                                  temperatura=temperatura, clima=clima,
                                  es_quincena=quincena, evento=evento,
                                  competencia=competencia)))
    if dia in ("sabado", "domingo"):
        # Sábado y domingo también son "fin de semana" (proposición A).
        marcos.append((Contexto, dict(dia="fin_de_semana")))

    # --- Clientes -----------------------------------------------------
    print("\n--- Clientes ---")
    tipo = preguntar_opcion("¿Qué tipo de público predomina?",
                            [("general", "General"), ("familia", "Familias"),
                             ("jovenes", "Jóvenes"), ("ejecutivo", "Ejecutivos")],
                            defecto="general")
    reservas = preguntar_opcion("¿Qué reservas hay?",
                                [("ninguna", "Ninguna"), ("grupos_grandes", "Grupos grandes"),
                                 ("mesas_chicas", "Mesas chicas")],
                                defecto="ninguna")
    marcos.append((Cliente, dict(tipo=tipo, reservas=reservas)))

    # --- Operación ----------------------------------------------------
    print("\n--- Operación ---")
    tarea = preguntar_opcion("¿Qué tarea operativa está en curso?",
                             [("ninguna", "Ninguna"), ("compra_diaria", "Compra diaria"),
                              ("ingreso_mercaderia", "Ingresa mercadería nueva (al depósito)"),
                              ("llegada_mercaderia", "Llega mercadería al local")],
                             defecto="ninguna")
    comanda = preguntar_opcion("¿Qué comanda ingresó?",
                               [("ninguna", "Ninguna"), ("carne", "Carne"),
                                ("sandwiches", "Sándwiches"), ("bebidas", "Bebidas")],
                               defecto="ninguna")
    faltante = preguntar_si_no("¿Hay faltantes críticos de insumos?", defecto=False)
    operacion = dict(quiebre_stock_critico=faltante)
    if tarea != "ninguna":
        operacion["tarea"] = tarea
    if comanda != "ninguna":
        operacion["comanda"] = comanda
    if tarea == "compra_diaria":
        operacion["duena_disponible"] = preguntar_si_no("¿La dueña está disponible para comprar?",
                                                        defecto=True)
    marcos.append((Operacion, operacion))

    # --- Proveedores --------------------------------------------------
    proveedor = {}
    if faltante:
        print("\n--- Proveedores (faltante crítico) ---")
        proveedor["cercanos_abiertos"] = preguntar_si_no("¿Hay negocios cercanos abiertos?")
        proveedor["carnicerias_abiertas"] = preguntar_si_no("¿Hay carnicerías abiertas?")
    if preguntar_si_no("¿Querés evaluar un cambio de proveedor?", defecto=False):
        proveedor["sostiene_precio"] = preguntar_si_no("¿El local favorito sostiene el precio?")
        proveedor["precio_mas_barato"] = preguntar_si_no("¿Otro local tiene un precio más barato?")
    if proveedor:
        marcos.append((Proveedor, proveedor))

    # --- Insumos y precios -------------------------------------------
    print("\n--- Insumos y precios ---")
    producto = preguntar_opcion(
        "¿Qué producto estás manejando ahora?",
        [("ninguno", "Ninguno en particular"), ("carne", "Carne"),
         ("comida_diaria", "Otra comida diaria"), ("cerveza", "Cerveza"), ("hielo", "Hielo"),
         ("bebidas_generales", "Bebida blanca, gaseosa o vino"),
         ("pizza_y_aderezos", "Pre-pizza, queso, jamón o salsa")],
        defecto="ninguno")
    insumo = {"carne": dict(nombre="carne", categoria="perecedero_diario"),
              "comida_diaria": dict(categoria="perecedero_diario"),
              "cerveza": dict(nombre="cerveza"), "hielo": dict(nombre="hielo"),
              "bebidas_generales": dict(categoria="bebidas_generales"),
              "pizza_y_aderezos": dict(categoria="pizza_y_aderezos")}.get(producto)
    if producto == "carne":
        insumo["apariencia_carne"] = preguntar_opcion(
            "¿Cómo se ve la carne?",
            [("normal", "Normal"), ("color_oscuro", "Color oscuro")], defecto="normal")
    if insumo:
        marcos.append((Insumo, insumo))
    if preguntar_si_no("¿Aumentó el costo de la carne?", defecto=False):
        marcos.append((Insumo, dict(aumento_costo_carne=True)))
    if preguntar_si_no("¿Aumentó el costo de las bebidas?", defecto=False):
        marcos.append((Insumo, dict(aumento_costo_bebida=True)))

    return _con_simbolicos(marcos)

def describir_hecho(hecho):
    """Representación legible de un hecho de marco para mostrar en consola."""
    nombre = type(hecho).__name__.replace("Marco", "")
    datos = ", ".join(f"{k}={v}" for k, v in dict(hecho).items()
                      if isinstance(k, str) and not k.startswith("__"))
    return f"{nombre}({datos})"
