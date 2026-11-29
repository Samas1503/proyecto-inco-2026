"""
REPL interactivo del Sistema Basado en Conocimiento (SBC) de inventarios.

Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026).

Se lanza con `sbc` a secas (sin argumentos) o `python -m motor_sbc.repl`.
Un solo AgenteSBC por sesión: los comandos cargan hechos, consultan el
motor y exploran el resultado (replay paso a paso, grafos, decisiones,
memoria, explicación estática de reglas).

    sbc> caso 1          # carga un caso formal (reinicia la memoria)
    sbc> hechos M frio   # agrega proposiciones (acumulativo)
    sbc> consultar       # corre el motor y muestra traza + resumen
    sbc> paso            # replay ciclo por ciclo
    sbc> salir

El formateo de la salida se reutiliza de `motor_sbc.cli` (no se duplica).
"""

import unicodedata

from .agente import AgenteSBC, CASOS
from .carga_interactiva import (
    EntradaTerminada,
    cargar_interactivo_completo,
    describir_hecho,
)
from .cli import (
    ANCHO,
    aplanar_entradas,
    descripcion,
    exportar_grafos,
    imprimir_explicacion_regla,
    imprimir_resultado,
    lineas_paso,
    ref_regla,
)
from .grafos import a_dot

PROMPT = "sbc> "

BANNER = "\n".join([
    "=" * ANCHO,
    " SBC — Sistema Basado en Conocimiento de inventarios (InCo 2026)",
    "=" * ANCHO,
    " Escribí 'ayuda' para ver los comandos y 'salir' para terminar.",
])

AYUDA = """\
Comandos disponibles (no distingue mayúsculas ni tildes):
  caso N              Carga el caso formal N (1, 2 o 3); reinicia la memoria
  hechos X Y Z        Agrega proposiciones por código o alias (acumulativo;
                      también separadas por coma: hechos M,W frio)
  interactivo         Carga los hechos del día con preguntas guiadas
  consultar           Ejecuta el motor y muestra la traza y el resumen
  paso                Muestra el siguiente ciclo de la última consulta
  grafo [ruta]        Sin ruta: muestra el DOT de ambos grafos por pantalla.
                      Con ruta: exporta inferencia y decisiones (.dot; .png
                      o .svg si graphviz está instalado)
  decisiones          Cadena causal de cada decisión (grafo de decisiones)
  memoria             Proposiciones actuales en la memoria de trabajo
  porque RN           Explicación estática de la regla RN (p.ej.: porque R5)
  limpiar             Reinicia el agente (memoria y traza vacías)
  ayuda               Esta ayuda
  salir               Cierra el REPL\
"""

# Verbo (normalizado: minúsculas, sin tildes) -> método del REPL.
COMANDOS = {
    "caso": "_cmd_caso",
    "hechos": "_cmd_hechos",
    "hecho": "_cmd_hechos",
    "interactivo": "_cmd_interactivo",
    "consultar": "_cmd_consultar",
    "consulta": "_cmd_consultar",
    "correr": "_cmd_consultar",
    "run": "_cmd_consultar",
    "paso": "_cmd_paso",
    "grafo": "_cmd_grafo",
    "grafos": "_cmd_grafo",
    "decisiones": "_cmd_decisiones",
    "memoria": "_cmd_memoria",
    "porque": "_cmd_porque",
    "limpiar": "_cmd_limpiar",
    "reiniciar": "_cmd_limpiar",
    "reset": "_cmd_limpiar",
    "ayuda": "_cmd_ayuda",
    "help": "_cmd_ayuda",
    "?": "_cmd_ayuda",
    "salir": "_cmd_salir",
    "exit": "_cmd_salir",
    "quit": "_cmd_salir",
}


def _normalizar_verbo(verbo):
    """Minúsculas sin tildes: 'porqué' -> 'porque', 'CASO' -> 'caso'."""
    verbo = verbo.strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", verbo)
        if unicodedata.category(c) != "Mn")


class _Sesion:
    """Estado del REPL: un solo AgenteSBC y el último resultado consultado."""

    def __init__(self, agente=None):
        self.agente = agente or AgenteSBC()
        self.resultado = None   # último resultado de consultar()
        self.ciclo = 0          # cursor del replay paso a paso

    def invalidar(self):
        """Los hechos cambiaron: el resultado anterior ya no refleja la memoria."""
        self.resultado = None
        self.ciclo = 0


def _asegurar_consulta(sesion):
    """Devuelve el último resultado; si no hay, consulta primero."""
    if sesion.resultado is not None:
        return sesion.resultado
    if not sesion.agente.iniciales \
            and not sesion.agente.proposiciones_en_memoria():
        print("No hay hechos cargados: usá 'caso', 'hechos' o 'interactivo' "
              "antes de consultar.")
        return None
    sesion.resultado = sesion.agente.consultar()
    sesion.ciclo = 0
    return sesion.resultado


# =====================================================================
# Comandos
# =====================================================================
def _cmd_caso(sesion, args):
    if not args:
        print("Uso: caso N   (N = 1, 2 o 3)")
        return
    try:
        numero = int(args[0])
    except ValueError:
        print(f"'{args[0]}' no es un número de caso válido.")
        return
    if numero not in CASOS:
        print(f"Caso inválido: {numero}. Disponibles: {sorted(CASOS)}")
        return
    sesion.agente.reiniciar()
    sesion.agente.cargar_caso(numero)
    sesion.invalidar()
    print(f"{CASOS[numero]['titulo']}")
    print(f"Hechos iniciales: {', '.join(sesion.agente.iniciales)}")


def _cmd_hechos(sesion, args):
    entradas = aplanar_entradas(args)
    if not entradas:
        print("Uso: hechos X Y Z   (códigos o alias: hechos M frio familia)")
        return
    antes = len(sesion.agente.no_reconocidos)
    cargados = sesion.agente.cargar_hechos(entradas)
    sesion.invalidar()
    if cargados:
        print(f"Cargadas: {', '.join(cargados)}")
    nuevos = sesion.agente.no_reconocidos[antes:]
    if nuevos:
        print(f"No reconocidas: {', '.join(str(e) for e in nuevos)}")
    if not cargados and not nuevos:
        print("Nada para cargar.")


def _cmd_interactivo(sesion, args):
    try:
        hechos = cargar_interactivo_completo()
    except (EntradaTerminada, KeyboardInterrupt):
        print("\n(carga interrumpida)")
        return
    sesion.agente.cargar_marcos(hechos)
    sesion.invalidar()
    marcos = [h for h in hechos if type(h).__name__ != "HechoSimbolico"]
    if marcos:
        print("\nHechos ingresados:")
        for hecho in marcos:
            print(f"  - {describir_hecho(hecho)}")
    cargadas = ", ".join(sesion.agente.iniciales) or "(ninguna)"
    print(f"Proposiciones verdaderas cargadas: {cargadas}")


def _cmd_consultar(sesion, args):
    resultado = _asegurar_consulta(sesion)
    if resultado is None:
        return
    imprimir_resultado(resultado)


def _cmd_paso(sesion, args):
    resultado = _asegurar_consulta(sesion)
    if resultado is None:
        return
    traza = resultado["traza"]
    if not traza:
        print("La última consulta no disparó reglas: fin.")
        return
    if sesion.ciclo >= len(traza):
        print("fin de la inferencia — no quedan más ciclos.")
        return
    paso = traza[sesion.ciclo]
    print(f"\nCiclo {sesion.ciclo + 1} — regla {ref_regla(paso)}")
    for linea in lineas_paso(paso, detalle=True):
        print(linea)
    sesion.ciclo += 1
    if sesion.ciclo >= len(traza):
        print("   (fin de la inferencia)")


def _cmd_grafo(sesion, args):
    resultado = _asegurar_consulta(sesion)
    if resultado is None:
        return
    if not args:
        print(a_dot(resultado["grafos"]["inferencia"],
                    titulo="Grafo de inferencia"))
        print()
        print(a_dot(resultado["grafos"]["decisiones"],
                    titulo="Grafo de decisiones"))
        return
    archivos, avisos = exportar_grafos(resultado, args[0])
    for ruta in archivos:
        print(f"Grafo exportado: {ruta}")
    for aviso in avisos:
        print(f"[AVISO] {aviso}")


def _cmd_decisiones(sesion, args):
    resultado = _asegurar_consulta(sesion)
    if resultado is None:
        return
    grafo = resultado["grafos"]["decisiones"]
    nodos = {n["id"]: n for n in grafo["nodos"]}
    acciones = [n for n in grafo["nodos"] if n["tipo"] == "accion"]
    if not acciones:
        print("No se dedujeron acciones: el grafo de decisiones está vacío.")
        return
    por_destino = {}
    for arista in grafo["aristas"]:
        por_destino.setdefault(arista["destino"], []).append(arista)
    explicaciones = {f"R{p['regla']}": p for p in resultado["traza"]
                     if isinstance(p.get("regla"), int)}

    print("\nDecisiones (cadena causal hacia cada acción):")

    def cadena(nodo_id, nivel, visitados):
        nodo = nodos.get(nodo_id)
        if nodo is None:
            return
        extra = ""
        if nodo["tipo"] == "inicial":
            extra = "  (hecho inicial)"
        elif nodo["tipo"] == "regla":
            paso = explicaciones.get(nodo_id)
            if paso and paso.get("premisa"):
                extra = f"  — porque {paso['premisa']}"
            if nodo.get("alerta"):
                extra += "  [ALERTA]"
        print(f"{'    ' * nivel}<- {nodo['etiqueta']}{extra}")
        if nodo_id in visitados:
            return
        visitados.add(nodo_id)
        for arista in por_destino.get(nodo_id, []):
            cadena(arista["origen"], nivel + 1, visitados)

    for accion in acciones:
        print(f"  {accion['etiqueta']}")
        for arista in por_destino.get(accion["id"], []):
            cadena(arista["origen"], 1, set())


def _cmd_memoria(sesion, args):
    codigos = sesion.agente.proposiciones_en_memoria()
    if not codigos:
        print("Memoria de trabajo vacía.")
        return
    print(f"\nProposiciones en memoria ({len(codigos)}):")
    for codigo in codigos:
        origen = "inicial" if codigo in sesion.agente.iniciales else "deducida"
        print(f"  {codigo:<3} {descripcion(codigo)}  [{origen}]")
    if sesion.agente.no_reconocidos:
        pendientes = ", ".join(str(e) for e in sesion.agente.no_reconocidos)
        print(f"Entradas no reconocidas pendientes: {pendientes}")


def _cmd_porque(sesion, args):
    if not args:
        print("Uso: porque RN   (p.ej.: porque R5 o porque 27)")
        return
    info = AgenteSBC.explicar_regla(args[0])
    if info is None:
        print(f"No encontré la regla '{args[0]}' en el catálogo.")
        return
    imprimir_explicacion_regla(info)


def _cmd_limpiar(sesion, args):
    sesion.agente.reiniciar()
    sesion.invalidar()
    print("Memoria reiniciada: el agente quedó como recién creado.")


def _cmd_ayuda(sesion, args):
    print(AYUDA)


def _cmd_salir(sesion, args):
    return False


# =====================================================================
# Bucle principal
# =====================================================================
def ejecutar_comando(sesion, linea):
    """Ejecuta una línea del REPL. Devuelve False si hay que terminar."""
    partes = linea.strip().split()
    if not partes:
        return True
    verbo, args = _normalizar_verbo(partes[0]), partes[1:]
    nombre = COMANDOS.get(verbo)
    if nombre is None:
        print(f"Comando no reconocido: '{partes[0]}'. Escribí 'ayuda' "
              "para ver la lista.")
        return True
    resultado = globals()[nombre](sesion, args)
    return resultado is not False


def bucle_repl(agente=None):
    """Bucle interactivo `sbc>`. Un solo agente por sesión.

    Maneja 'salir', EOF (Ctrl+D) y Ctrl+C sin traceback.
    """
    sesion = _Sesion(agente)
    print(BANNER)
    while True:
        try:
            linea = input(PROMPT)
        except EOFError:
            print()   # Ctrl+D: cierre limpio
            break
        except KeyboardInterrupt:
            print("\n(Ctrl+C — escribí 'salir' para terminar)")
            continue
        try:
            continuar = ejecutar_comando(sesion, linea)
        except KeyboardInterrupt:
            print("\n(interrumpido)")
            continuar = True
        except Exception as error:   # un comando roto no tira el REPL
            print(f"[error] {error}")
            continuar = True
        if not continuar:
            break
    print("Hasta luego.")


def main():
    """Punto de entrada de `python -m motor_sbc.repl`."""
    try:
        import sys
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    bucle_repl()


if __name__ == "__main__":
    main()
