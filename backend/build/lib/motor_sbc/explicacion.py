"""
Módulo de Explicación del Sistema Experto
Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026)
Punto 5: Desarrollador de Interfaz y Módulo de Explicación

Objetivo
--------
Cada vez que se dispara una regla, el sistema imprime un mensaje claro que
justifica la decisión, por ejemplo:

    -> Sugerencia: Ofrecer menú caliente (sopas) (N)
          porque la temperatura es fría (M) (Regla R_E / R5: M → N)

Cómo funciona (sin tocar el código de los otros puntos)
-------------------------------------------------------
`instrumentar(ClaseMotor)` envuelve cada regla (@Rule) de la clase. Cuando la
regla se dispara:

  1. se ejecuta la acción original (declara hechos, etc.),
  2. se silencia su `print` propio (se muestra solo con el "detalle técnico"),
  3. se imprime la explicación del CATALOGO, con la regla, la premisa y la
     conclusión, y se guarda en la traza para el resumen final.

La regla se identifica por el nombre de su función: `r19_...`, `regla_r5_...`,
`regla_5_...` o `r_s_...` (numeración R1..R30 = R_A..R_AD de la tabla de
formalización).

Si una regla no está en el catálogo (por ejemplo las del Punto 3 que todavía
no se cargaron), se muestra su propio mensaje y se registra igual en la traza.

Cómo agregar la explicación de una regla nueva
----------------------------------------------
    from explicacion import registrar_explicacion
    registrar_explicacion(
        1, premisa="es fin de semana (A)", conclusion="Aumentar la compra (C)",
        formal="A → C", deduce=("C",))

También se puede llamar directamente desde dentro de una regla:
    explicar(7, premisa="...", conclusion="...", formal="...")
"""

import contextlib
import functools
import io
import re

from .marcos import Rule, EXPERTA_DISPONIBLE

# =====================================================================
# 1. CATÁLOGO DE EXPLICACIONES (número de regla -> justificación)
#    El número sigue la tabla de formalización: R1 = R_A, ..., R30 = R_AD.
#    Las proposiciones (A..BN) son las del diccionario formal.
# =====================================================================
CATALOGO = {
    # --- Módulo A: Predicción de demanda y menú (R_A a R_K) ---
    1: dict(
        premisa="es fin de semana o domingo (A o B)",
        conclusion="Aumentar la compra de mercadería (C) y surtir para mañana, tarde y noche (D)",
        formal="A ∨ B → C ∧ D", deduce=("C", "D")),
    2: dict(
        premisa="hay partido Boca/River (E)",
        conclusion="Planificar turnos temprano y tarde (F)",
        formal="E → F", deduce=("F",)),
    3: dict(
        premisa="hay partido Boca/River (E)",
        conclusion="Comprar bebidas de forma gradual (G) y no de golpe (H)",
        formal="E → G ∧ H", deduce=("G", "H")),
    4: dict(
        premisa="hay Desfile del 23 de Agosto (I) y la competencia es alta (J)",
        conclusion="Reducir la expectativa de demanda (K) y evitar el sobrestock (L)",
        formal="I ∧ J → K ∧ L", deduce=("K", "L")),
    7: dict(
        premisa="es quincena (Q), el clima es soleado (R) y hay reservas de grupos grandes (S)",
        conclusion="Se espera alta bebida y baja comida (T)",
        formal="Q ∧ R ∧ S → T", deduce=("T",)),
    8: dict(
        premisa="se espera alta bebida y baja comida (T)",
        conclusion="Aumentar la compra de destilados y snacks (U)",
        formal="T → U", deduce=("U",)),
    9: dict(
        premisa="se espera alta bebida y baja comida (T)",
        conclusion="Reducir la compra de vegetales (V)",
        formal="T → V", deduce=("V",)),
    11: dict(
        premisa="el tipo de cliente es Jóvenes (Y)",
        conclusion="Los comensales prefieren bebidas y sándwiches (Z)",
        formal="Y → Z", deduce=("Z",)),

    # --- Módulo B: Compras y prioridades (R_L a R_R) ---
    12: dict(
        premisa="el producto es cerveza (AA)",
        conclusion="Prioridad de compra alta y rotación muy rápida (AB)",
        formal="AA → AB", deduce=("AB",)),
    13: dict(
        premisa="el producto es pre-pizza, queso, jamón o salsa (AC)",
        conclusion="Prioridad de compra alta y rotación rápida (AD)",
        formal="AC → AD", deduce=("AD",)),
    14: dict(
        premisa="la tarea es compra diaria (AE)",
        conclusion="Desplazarse a los mercados favoritos (AF)",
        formal="AE → AF", deduce=("AF",)),
    15: dict(
        premisa="la tarea es compra diaria (AE)",
        conclusion="Pagar con efectivo, transferencia o tarjeta (AG)",
        formal="AE → AG", deduce=("AG",)),
    16: dict(
        premisa="la dueña no está disponible (AH)",
        conclusion="Delegar la compra a la encargada de caja (AI)",
        formal="AH → AI", deduce=("AI",)),
    17: dict(
        premisa="el producto es hielo o cerveza (AJ o AA)",
        conclusion="Comprar a proveedores fijos (AK)",
        formal="AJ ∨ AA → AK", deduce=("AK",)),
    18: dict(
        premisa="el local favorito no sostiene el precio (AL) y otro local tiene precio más barato (AM)",
        conclusion="Cambiar de local/proveedor (AN)",
        formal="AL ∧ AM → AN", deduce=("AN",)),

    # --- R5, R6 y R10 (módulo A) ---
    5: dict(
        premisa="la temperatura es fría (M)",
        conclusion="Ofrecer menú caliente (sopas) (N)",
        formal="M → N", deduce=("N",)),
    6: dict(
        premisa="la temperatura es fría (M)",
        conclusion="Mantener el menú habitual y ofrecer sándwiches y pizzas (O, P)",
        formal="M → O ∧ P", deduce=("O", "P")),
    10: dict(
        premisa="el tipo de cliente es Familia (W)",
        conclusion="Los comensales prefieren menú al plato (X)",
        formal="W → X", deduce=("X",)),

    # --- Módulo C: Almacenamiento y Conservación (R_S a R_Y) ---
    19: dict(
        premisa="el producto es bebida blanca, gaseosa o vino (AO)",
        conclusion="Almacenar en el depósito (AP)",
        formal="AO → AP", deduce=("AP",)),
    20: dict(
        premisa="ingresa mercadería nueva (AQ)",
        conclusion="Ubicar lo nuevo atrás y lo viejo adelante (PEPS/FIFO) (AR)",
        formal="AQ → AR", deduce=("AR",)),
    21: dict(
        premisa="el producto es carne o comida diaria (AS)",
        conclusion="Guardar poco tiempo y comprar a diario (AT)",
        formal="AS → AT", deduce=("AT",)),
    22: dict(
        premisa="el producto es carne (AU)",
        conclusion="Separar en porciones con folex (AV) y registrar la carne en folex (AW)",
        formal="AU → AV ∧ AW", deduce=("AV", "AW")),
    23: dict(
        premisa="la carne ya está fraccionada en folex (AW)",
        conclusion="Congelar de inmediato (AX)",
        formal="AW → AX", deduce=("AX",)),
    24: dict(
        premisa="ingresa una comanda de carne (AY)",
        conclusion="Sacar la porción congelada directo a la plancha (AZ)",
        formal="AY → AZ", deduce=("AZ",)),
    25: dict(
        premisa="llega mercadería al local (BA)",
        conclusion="Acomodar lugares y conservar para las horas pico (BB)",
        formal="BA → BB", deduce=("BB",)),

    # --- Módulo D: Operación en servicio / crisis (R_Z a R_AA) ---
    26: dict(
        premisa="hay un faltante crítico (BC) y hay negocios cercanos abiertos (BD)",
        conclusion="Mandar un empleado a comprar de urgencia (BE)",
        formal="BC ∧ BD → BE", deduce=("BE",)),
    27: dict(
        tipo="alerta",
        premisa="hay un faltante crítico (BC), es domingo por la tarde (BF) "
                "y las carnicerías están cerradas (BG)",
        conclusion="Dar de baja el producto y ofrecer una alternativa (BH)",
        formal="BC ∧ BF ∧ BG → BH", deduce=("BH",)),

    # --- Módulo E: Mermas y ajuste de precios (R_AB a R_AD) ---
    28: dict(
        tipo="alerta",
        premisa="el color de la carne es oscuro (BI)",
        conclusion="Separarla de la venta y cocinarla para animales de la calle (BJ)",
        formal="BI → BJ", deduce=("BJ",)),
    29: dict(
        premisa="aumentó el costo de la carne (BK)",
        conclusion="Trasladar el aumento al precio del plato (BL)",
        formal="BK → BL", deduce=("BL",)),
    30: dict(
        premisa="aumentó el costo de la bebida (BM)",
        conclusion="Mantener el precio de la bebida para fidelizar (BN)",
        formal="BM → BN", deduce=("BN",)),
}


def registrar_explicacion(numero, premisa, conclusion, formal="",
                          tipo="sugerencia", deduce=()):
    """Agrega (o reemplaza) la explicación de la regla `numero` en el catálogo."""
    CATALOGO[int(numero)] = dict(premisa=premisa, conclusion=conclusion,
                                 formal=formal, tipo=tipo, deduce=tuple(deduce))


# =====================================================================
# 2. ESTADO (traza de la consulta actual y opciones de visualización)
# =====================================================================
class _Estado:
    def __init__(self):
        self.detalle = False   # True: muestra también el print propio de cada regla
        self.imprimir = True   # False: modo librería, registra la traza sin imprimir
        self.reiniciar()

    def reiniciar(self):
        self.traza = []        # explicaciones mostradas, en orden de disparo
        self.vistas = set()    # reglas ya explicadas (evita repetir la misma)
        self.disparos = 0      # cantidad total de ejecuciones de reglas


ESTADO = _Estado()


def reiniciar():
    """Limpia la traza. Llamar antes de cada nueva consulta."""
    ESTADO.reiniciar()


def activar_detalle(valor=True):
    """Muestra (o no) el mensaje técnico propio de cada regla bajo la explicación."""
    ESTADO.detalle = bool(valor)


def activar_impresion(valor=True):
    """Activa o silencia la impresión de explicaciones por stdout.

    Las interfaces de consola la dejan activada; cuando el paquete se usa
    como librería (AgenteSBC, API, Streamlit) se desactiva y la traza se
    consume estructurada desde ESTADO.traza.
    """
    ESTADO.imprimir = bool(valor)


# =====================================================================
# 3. IDENTIFICACIÓN DE REGLAS Y FORMATO
# =====================================================================
def _letras_a_numero(letras):
    """'A' -> 1, 'Z' -> 26, 'AA' -> 27, 'AD' -> 30 (columnas tipo planilla)."""
    n = 0
    for c in letras.upper():
        n = n * 26 + (ord(c) - ord("A") + 1)
    return n


def _numero_a_letras(n):
    """1 -> 'A', 26 -> 'Z', 27 -> 'AA', 30 -> 'AD'."""
    letras = ""
    while n > 0:
        n, resto = divmod(n - 1, 26)
        letras = chr(ord("A") + resto) + letras
    return letras


def numero_de_regla(nombre_funcion):
    """
    Devuelve el número de regla (int) a partir del nombre de la función, o None.
    Reconoce: r19_xxx, regla_r5_xxx, regla_5_xxx, r_s_xxx, regla_r_s_xxx.
    """
    nombre = nombre_funcion.lower()
    m = re.match(r"^(?:regla_)?r_?(\d+)(?:_|$)", nombre) or \
        re.match(r"^(?:regla_)?(\d+)(?:_|$)", nombre)
    if m:
        return int(m.group(1))
    m = re.match(r"^(?:regla_)?r_([a-z]{1,2})(?:_|$)", nombre)
    if m:
        return _letras_a_numero(m.group(1))
    return None


def _etiqueta(numero):
    return f"R_{_numero_a_letras(numero)} / R{numero}"


# =====================================================================
# 4. EXPLICAR UNA DECISIÓN
# =====================================================================
def explicar(regla, premisa=None, conclusion=None, formal=None,
             tipo=None, deduce=None):
    """
    Imprime la justificación de una decisión y la guarda en la traza.

    regla : número de regla (5, 19, ...). Si hay datos en el CATALOGO se usan
            como valores por defecto; lo que se pase explícitamente los pisa.
    Devuelve True si se imprimió, False si esa regla ya había sido explicada.
    """
    base = CATALOGO.get(regla, {})
    premisa = premisa or base.get("premisa", "se cumplen sus condiciones")
    conclusion = conclusion or base.get("conclusion", "se aplica la acción de la regla")
    formal = formal if formal is not None else base.get("formal", "")
    tipo = tipo or base.get("tipo", "sugerencia")
    deduce = tuple(deduce) if deduce is not None else tuple(base.get("deduce", ()))

    if regla in ESTADO.vistas:
        return False
    ESTADO.vistas.add(regla)

    etiqueta = _etiqueta(regla) if isinstance(regla, int) else str(regla)
    refuerzo = f": {formal}" if formal else ""
    prefijo = " !! ALERTA" if tipo == "alerta" else " -> Sugerencia"
    if ESTADO.imprimir:
        print(f"{prefijo}: {conclusion}")
        print(f"      porque {premisa} (Regla {etiqueta}{refuerzo})")

    ESTADO.traza.append(dict(regla=regla, etiqueta=etiqueta, conclusion=conclusion,
                             premisa=premisa, formal=formal, tipo=tipo, deduce=deduce))
    return True


def resumen():
    """Imprime el resumen de todas las decisiones de la consulta actual."""
    print("\n" + "=" * 70)
    print(" RESUMEN DE DECISIONES DEL SISTEMA")
    print("=" * 70)
    if not ESTADO.traza:
        print(" Ninguna regla se disparó con los hechos ingresados.")
        return
    for i, t in enumerate(ESTADO.traza, 1):
        marca = "ALERTA" if t["tipo"] == "alerta" else "      "
        print(f" {i:>2}. [{t['etiqueta']:<10}] {marca} {t['conclusion']}")
    deducidas = []
    for t in ESTADO.traza:
        for c in t["deduce"]:
            if c not in deducidas:
                deducidas.append(c)
    if deducidas:
        print(f"\n Proposiciones deducidas: {', '.join(deducidas)}")
    print(f" Reglas disparadas: {len(ESTADO.traza)}")


# =====================================================================
# 5. ENGANCHE CON EXPERTA (envuelve cada @Rule sin modificar su código)
# =====================================================================
def _envolver(funcion):
    nombre = funcion.__name__

    @functools.wraps(funcion)
    def envoltura(*args, **kwargs):
        ESTADO.disparos += 1
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            resultado = funcion(*args, **kwargs)
        texto_propio = salida.getvalue().rstrip()

        numero = numero_de_regla(nombre)
        if numero is not None and numero in CATALOGO:
            if explicar(numero) and ESTADO.detalle and texto_propio and ESTADO.imprimir:
                for linea in texto_propio.splitlines():
                    print(f"      [detalle] {linea.strip()}")
        else:
            # Regla sin explicación registrada: se muestra su propio mensaje.
            clave = numero if numero is not None else nombre
            if clave not in ESTADO.vistas:
                ESTADO.vistas.add(clave)
                etiqueta = _etiqueta(numero) if numero is not None else nombre
                if ESTADO.imprimir:
                    if texto_propio:
                        print(texto_propio)
                    else:
                        print(f" -> Regla disparada: {etiqueta} (sin explicación registrada)")
                ESTADO.traza.append(dict(
                    regla=clave, etiqueta=etiqueta, tipo="sugerencia", formal="",
                    premisa="", deduce=(),
                    conclusion=f"Regla {etiqueta} disparada (sin explicación registrada)"))
        return resultado

    return envoltura


def instrumentar(clase_motor):
    """
    Envuelve todas las reglas de `clase_motor` (y de sus clases base) para que
    cada disparo genere su explicación. Es idempotente: se puede llamar varias
    veces sobre la misma clase.
    """
    if not EXPERTA_DISPONIBLE:
        return clase_motor
    for clase in clase_motor.__mro__:
        for valor in vars(clase).values():
            if isinstance(valor, Rule) and valor._wrapped is not None \
                    and not getattr(valor, "_explicada", False):
                valor._wrapped = _envolver(valor._wrapped)
                valor._explicada = True
    return clase_motor
