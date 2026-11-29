"""
Interfaz de Consola del Sistema Experto
Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026)
Punto 5: Desarrollador de Interfaz y Módulo de Explicación

Uso:
    python interfaz.py                 # menú interactivo
    python interfaz.py --caso 3        # ejecuta directo un caso de uso (1, 2 o 3)
    python interfaz.py --caso 1 --detalle   # además muestra el detalle técnico

Flujo: preguntas al usuario -> hechos (Marcos + HechoSimbolico) -> motor
(`motor_completo.MotorCompleto`) -> explicación de cada regla disparada.
"""

import argparse
import sys

from . import explicacion
from . import motor_completo
from .marcos import (
    Contexto, Cliente, Insumo, Proveedor, Operacion,
    DICCIONARIO_PROPOSICIONES, HechoSimbolico,
    cargar_caso_1, cargar_caso_2, cargar_caso_3,
)

MAX_DISPAROS = 500   # tope de seguridad contra bucles infinitos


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


# =====================================================================
# 3. EJECUCIÓN DEL MOTOR
# =====================================================================
def _describir(hecho):
    nombre = type(hecho).__name__.replace("Marco", "")
    datos = ", ".join(f"{k}={v}" for k, v in dict(hecho).items()
                      if isinstance(k, str) and not k.startswith("__"))
    return f"{nombre}({datos})"


def ejecutar(hechos, titulo):
    """Carga los hechos en un motor nuevo, lo ejecuta y explica cada decisión."""
    print("\n" + "=" * 70)
    print(f" {titulo}")
    print("=" * 70)
    print("\nHechos ingresados (Memoria de Trabajo inicial):")
    for h in hechos:
        if type(h).__name__ != "HechoSimbolico":
            print(f"  - {_describir(h)}")
    codigos = [h["codigo"] for h in hechos if type(h).__name__ == "HechoSimbolico"]
    if codigos:
        print(f"  - Proposiciones verdaderas: {', '.join(codigos)}")

    explicacion.reiniciar()
    motor = motor_completo.MotorCompleto()
    motor.reset()
    for h in hechos:
        motor.declare(h)

    print("\nEncadenamiento hacia adelante:\n")
    motor.run(steps=MAX_DISPAROS)
    if explicacion.ESTADO.disparos >= MAX_DISPAROS:
        print(f"\n[AVISO] Se alcanzó el tope de {MAX_DISPAROS} disparos: posible bucle de reglas.")
    explicacion.resumen()
    if not motor_completo.REGLAS_AB_CARGADAS:
        print("\n[Nota] Faltan las reglas de los módulos A y B (Punto 3): "
              "solo están activas R5, R6 y R10 de demostración.")


# =====================================================================
# 4. MENÚ PRINCIPAL
# =====================================================================
CASOS = {
    "1": ("CASO 1: Ajuste de menú por clima frío y público familiar", cargar_caso_1),
    "2": ("CASO 2: Alta demanda por quincena, sol y grupos grandes", cargar_caso_2),
    "3": ("CASO 3: Crisis de abastecimiento un domingo por la tarde", cargar_caso_3),
}


def mostrar_menu():
    estado = "activado" if explicacion.ESTADO.detalle else "desactivado"
    print("\n" + "=" * 70)
    print(" SISTEMA EXPERTO - OPTIMIZACIÓN DE INVENTARIOS Y REDUCCIÓN DE DESPERDICIOS")
    print("=" * 70)
    print("  1) Caso de uso 1: clima frío y público familiar")
    print("  2) Caso de uso 2: quincena, sol y grupos grandes")
    print("  3) Caso de uso 3: crisis domingo por la tarde")
    print("  4) Ingresar los hechos del día (preguntas)")
    print(f"  5) Detalle técnico de las reglas: {estado} (cambiar)")
    print("  0) Salir")


def menu():
    if not motor_completo.REGLAS_AB_CARGADAS:
        print("\n[AVISO] No se encontró 'reglas_modulos_a_b.py' (Punto 3). Se usan solo "
              "las reglas de demostración R5, R6 y R10 para los módulos A y B.")
    while True:
        mostrar_menu()
        try:
            opcion = _leer("\nElegí una opción: ")
        except EntradaTerminada:
            break
        if opcion in CASOS:
            titulo, cargador = CASOS[opcion]
            ejecutar(cargador(), titulo)
        elif opcion == "4":
            try:
                hechos = cargar_interactivo_completo()
            except EntradaTerminada:
                break
            ejecutar(hechos, "CONSULTA CON HECHOS DEL DÍA")
        elif opcion == "5":
            explicacion.activar_detalle(not explicacion.ESTADO.detalle)
        elif opcion == "0":
            break
        else:
            print("Opción no válida.")
    print("\nHasta luego.")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # tildes y símbolos en Windows
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Interfaz del sistema experto (InCo)")
    parser.add_argument("--caso", choices=sorted(CASOS), help="ejecuta directo un caso de uso")
    parser.add_argument("--detalle", action="store_true",
                        help="muestra el detalle técnico de cada regla")
    args = parser.parse_args()
    explicacion.activar_detalle(args.detalle)
    if args.caso:
        titulo, cargador = CASOS[args.caso]
        ejecutar(cargador(), titulo)
    else:
        menu()


if __name__ == "__main__":
    main()
