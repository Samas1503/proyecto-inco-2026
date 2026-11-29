"""
CLI one-shot del Sistema Basado en Conocimiento (SBC) de inventarios.

Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026).

Uso (entry point `sbc`, ver pyproject.toml):

    sbc                          # sin argumentos: abre el REPL interactivo
    sbc --caso 1                 # ejecuta un caso formal (1, 2 o 3)
    sbc --hechos M,W             # hechos por código...
    sbc --hechos frio familia    # ...o por alias, separados por coma o espacio
    sbc --interactivo            # preguntas del día (carga guiada)
    sbc --caso 3 --paso-a-paso   # inferencia ciclo por ciclo
    sbc --caso 1 --grafo g.dot   # exporta grafos (.dot; .png/.svg con graphviz)
    sbc --hechos BC,BF,BG --json # salida JSON puro (consumible por scripts)
    sbc --caso 1 --detalle       # agrega forma lógica y etiqueta interna

La CLI nunca habla con el motor directamente: consume `AgenteSBC`, que
devuelve el resultado estructurado. Las funciones de formateo de este
módulo se reutilizan desde `repl.py`.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from .agente import AgenteSBC, CASOS, resolver_codigo
from .carga_interactiva import (
    EntradaTerminada,
    cargar_interactivo_completo,
    describir_hecho,
)
from .grafos import a_dot
from .marcos import DICCIONARIO_PROPOSICIONES

ANCHO = 70   # ancho de las secciones, como en la interfaz legada


# =====================================================================
# 1. FORMATEO DE SALIDA (compartido con el REPL)
# =====================================================================
def descripcion(codigo):
    """Descripción legible de una proposición del diccionario formal."""
    return DICCIONARIO_PROPOSICIONES.get(codigo, {}).get("desc", codigo)


def ref_regla(paso):
    """Referencia corta de la regla de un paso de traza: 'R5', 'R27'."""
    regla = paso.get("regla")
    return f"R{regla}" if isinstance(regla, int) else str(regla)


def lineas_paso(paso, detalle=False):
    """Devuelve las líneas de un paso de la traza, estilo interfaz legada.

    detalle=True agrega la etiqueta interna (R_E / R5) y la forma lógica
    (M → N) a la referencia de la regla.
    """
    prefijo = " !! ALERTA" if paso.get("tipo") == "alerta" else " -> Sugerencia"
    lineas = [f"{prefijo}: {paso.get('conclusion', '')}"]
    if detalle:
        ref = f"Regla {paso.get('etiqueta') or ref_regla(paso)}"
        if paso.get("formal"):
            ref += f": {paso['formal']}"
    else:
        ref = f"Regla {ref_regla(paso)}"
    if paso.get("premisa"):
        lineas.append(f"      porque {paso['premisa']} ({ref})")
    return lineas


def imprimir_hechos_iniciales(resultado):
    """Sección 'Hechos iniciales' del reporte de una consulta."""
    print("Hechos iniciales:")
    if not resultado["iniciales"]:
        print("  (memoria de trabajo sin proposiciones simbólicas)")
    for codigo in resultado["iniciales"]:
        print(f"  - {codigo}: {descripcion(codigo)}")


def imprimir_traza(resultado, detalle=False, paso_a_paso=False):
    """Sección 'Encadenamiento hacia adelante' del reporte.

    paso_a_paso=True encabeza cada paso con 'Ciclo k — regla Rn'.
    """
    print("\nEncadenamiento hacia adelante:")
    traza = resultado["traza"]
    if not traza:
        print("  (ninguna regla se disparó con los hechos ingresados)")
        return
    for ciclo, paso in enumerate(traza, 1):
        if paso_a_paso:
            print(f"\nCiclo {ciclo} — regla {ref_regla(paso)}")
        for linea in lineas_paso(paso, detalle=detalle):
            print(linea)


def imprimir_resumen(resultado, detalle=False):
    """Sección 'Resumen' numerada: decisiones, deducidas y cantidad de reglas."""
    print("\n" + "=" * ANCHO)
    print(" RESUMEN DE DECISIONES DEL SISTEMA")
    print("=" * ANCHO)
    traza = resultado["traza"]
    if not traza:
        print(" Ninguna regla se disparó con los hechos ingresados.")
        return
    for i, paso in enumerate(traza, 1):
        etiqueta = paso.get("etiqueta") if detalle else ref_regla(paso)
        marca = "ALERTA" if paso.get("tipo") == "alerta" else ""
        print(f" {i:>2}. [{etiqueta:<10}] {marca:<6} {paso.get('conclusion', '')}")
    if resultado["deducidas"]:
        print(f"\n Proposiciones deducidas: {', '.join(resultado['deducidas'])}")
    print(f" Reglas disparadas: {len(traza)}")
    if resultado.get("tope_alcanzado"):
        print(" [AVISO] Se alcanzó el tope de disparos: posible bucle de reglas.")


def imprimir_parseo(parseo):
    """Muestra cómo el sistema interpretó la consulta en lenguaje natural."""
    print("\nInterpretación de la consulta:")
    if not parseo["reconocidos"] and not parseo["negados"]:
        print("  (no se reconoció ningún hecho del dominio; "
              "probá mencionar clima, clientes, stock o eventos)")
    for entrada in parseo["reconocidos"]:
        marca = " (implicado)" if entrada.get("implicado") else ""
        print(f"  ✓ {entrada['codigo']:<4} {descripcion(entrada['codigo'])}{marca}"
              f"   <- \"{entrada['frase']}\"")
    for entrada in parseo["negados"]:
        print(f"  ✗ {entrada['codigo']:<4} {descripcion(entrada['codigo'])}"
              f"   <- \"{entrada['frase']}\" (descartado por negación)")


def imprimir_resultado(resultado, titulo=None, detalle=False, paso_a_paso=False):
    """Reporte completo de una consulta: avisos + hechos + traza + resumen."""
    if titulo:
        print("\n" + "=" * ANCHO)
        print(f" {titulo}")
        print("=" * ANCHO)
    if resultado["no_reconocidos"]:
        entradas = ", ".join(str(e) for e in resultado["no_reconocidos"])
        print(f"\n[AVISO] No se reconocieron estas entradas: {entradas}")
    print()
    imprimir_hechos_iniciales(resultado)
    imprimir_traza(resultado, detalle=detalle, paso_a_paso=paso_a_paso)
    imprimir_resumen(resultado, detalle=detalle)


def imprimir_explicacion_regla(info):
    """Explicación estática de una regla del catálogo (comando 'porque')."""
    tipo = info.get("tipo", "sugerencia")
    print(f"\nRegla R{info['numero']} — tipo: {tipo}")
    if info.get("formal"):
        print(f"  Forma lógica: {info['formal']}")
    if info.get("premisa"):
        print(f"  Premisa:      {info['premisa']}")
    if info.get("conclusion"):
        print(f"  Conclusión:   {info['conclusion']}")
    deduce = info.get("deduce") or ()
    if deduce:
        print(f"  Deduce:       {', '.join(deduce)}")


# =====================================================================
# 2. EXPORTACIÓN DE GRAFOS (.dot directo; .png/.svg vía graphviz)
# =====================================================================
def _escribir_texto(ruta, contenido):
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(contenido)
        if not contenido.endswith("\n"):
            archivo.write("\n")


def exportar_grafo(grafo, ruta, titulo):
    """Escribe un grafo en `ruta` según su extensión.

    .dot      -> texto DOT directo.
    .png/.svg -> renderiza con el binario `dot` de graphviz; si no está
                 instalado (o falla), deja el .dot al lado y avisa.
    Otra ext. -> se trata como .dot.

    Devuelve (archivos_generados, avisos).
    """
    archivos, avisos = [], []
    dot = a_dot(grafo, titulo=titulo)
    base, ext = os.path.splitext(ruta)
    ext = ext.lower()

    if ext not in (".png", ".svg"):
        try:
            _escribir_texto(ruta, dot)
        except OSError as error:
            avisos.append(f"No se pudo escribir el grafo en {ruta}: {error}")
            return archivos, avisos
        archivos.append(ruta)
        if ext != ".dot":
            avisos.append(
                f"Extensión '{ext or '(ninguna)'}' no reconocida: "
                f"se escribió el grafo en formato DOT en {ruta}.")
        return archivos, avisos

    binario = shutil.which("dot")
    destino_dot = base + ".dot"
    if binario is None:
        _escribir_texto(destino_dot, dot)
        archivos.append(destino_dot)
        avisos.append(
            f"graphviz (binario 'dot') no está instalado: no se pudo generar "
            f"{ruta}; se dejó el grafo en formato DOT en {destino_dot}.")
        return archivos, avisos

    tmp_ruta = None
    try:
        with tempfile.NamedTemporaryFile(
                "w", suffix=".dot", delete=False, encoding="utf-8") as tmp:
            tmp.write(dot)
            tmp_ruta = tmp.name
        subprocess.run([binario, f"-T{ext[1:]}", tmp_ruta, "-o", ruta],
                       check=True, capture_output=True, text=True)
        archivos.append(ruta)
    except (OSError, subprocess.CalledProcessError) as error:
        _escribir_texto(destino_dot, dot)
        archivos.append(destino_dot)
        avisos.append(
            f"No se pudo generar {ruta} con graphviz ({error}): "
            f"se dejó el grafo en formato DOT en {destino_dot}.")
    finally:
        if tmp_ruta:
            try:
                os.unlink(tmp_ruta)
            except OSError:
                pass
    return archivos, avisos


def ruta_decisiones_sugerida(ruta_inferencia):
    """Ruta del grafo de decisiones asociada a la de inferencia.

    'salida.dot' -> 'salida.decisiones.dot'; 'salida.png' -> 'salida.decisiones.png'.
    """
    base, ext = os.path.splitext(ruta_inferencia)
    return f"{base}.decisiones{ext or '.dot'}"


def exportar_grafos(resultado, ruta_inferencia=None, ruta_decisiones=None):
    """Exporta el grafo de inferencia y/o el de decisiones.

    Si solo se da `ruta_inferencia`, el de decisiones va a la ruta con
    sufijo '.decisiones'. Devuelve (archivos_generados, avisos).
    """
    grafos = resultado.get("grafos") or {}
    archivos, avisos = [], []
    if ruta_inferencia:
        generados, mensajes = exportar_grafo(
            grafos.get("inferencia", {}), ruta_inferencia, "Grafo de inferencia")
        archivos += generados
        avisos += mensajes
        if ruta_decisiones is None:
            ruta_decisiones = ruta_decisiones_sugerida(ruta_inferencia)
    if ruta_decisiones:
        generados, mensajes = exportar_grafo(
            grafos.get("decisiones", {}), ruta_decisiones, "Grafo de decisiones")
        archivos += generados
        avisos += mensajes
    return archivos, avisos


# =====================================================================
# 3. ARGUMENTOS Y PUNTO DE ENTRADA
# =====================================================================
def _aplanar(argumentos):
    """Aplana listas/tuplas anidadas de argumentos en una lista de strings."""
    plano = []
    for argumento in argumentos or []:
        if isinstance(argumento, (list, tuple)):
            plano.extend(_aplanar(argumento))
        else:
            plano.append(str(argumento))
    return plano


def _greedy_entradas(palabras):
    """Agrupa palabras consecutivas en la entrada más larga que resuelva.

    Permite alias multi-palabra escritos sin comillas ("fin de semana",
    "grupos grandes"): en cada posición se prueba primero el grupo más
    largo posible; si nada resuelve, la palabra pasa sola (quedará como
    no reconocida al cargar).
    """
    entradas = []
    i = 0
    while i < len(palabras):
        for j in range(len(palabras), i, -1):
            candidato = " ".join(palabras[i:j])
            if resolver_codigo(candidato) is not None:
                entradas.append(candidato)
                i = j
                break
        else:
            entradas.append(palabras[i])
            i += 1
    return entradas


def aplanar_entradas(argumentos):
    """Normaliza los valores de --hechos (o del comando `hechos`) a entradas.

    Acepta '--hechos M,W', '--hechos frio familia', '--hechos "frio,familia"'
    y '--hechos fin de semana'. Las comas/puntos y coma separan entradas (son
    barrera dura: nunca se unen palabras de lados distintos de una coma);
    dentro de cada tramo se agrupan palabras por greedy matching de alias.
    """
    entradas, grupo = [], []
    for token in _aplanar(argumentos):
        for k, pieza in enumerate(re.split(r"[,;]", token)):
            if k > 0:
                entradas.extend(_greedy_entradas(grupo))
                grupo = []
            grupo.extend(pieza.split())
    entradas.extend(_greedy_entradas(grupo))
    return entradas


def construir_parser():
    parser = argparse.ArgumentParser(
        prog="sbc",
        description="Sistema Basado en Conocimiento para optimización de "
                    "inventarios gastronómicos (InCo 2026). Sin argumentos "
                    "abre el REPL interactivo.")
    fuente = parser.add_mutually_exclusive_group()
    fuente.add_argument("--caso", type=int, choices=sorted(CASOS), metavar="N",
                        help="ejecuta un caso formal (1, 2 o 3)")
    fuente.add_argument("--hechos", nargs="+", action="append", metavar="X",
                        help="proposiciones por código o alias, separadas por "
                             "coma o espacio (p.ej.: --hechos M,W o --hechos frio familia)")
    fuente.add_argument("--interactivo", action="store_true",
                        help="carga los hechos del día con preguntas guiadas")
    fuente.add_argument("--texto", metavar="FRASE",
                        help="consulta en lenguaje natural "
                             "(p.ej.: --texto 'hace frío y vienen familias')")
    parser.add_argument("--json", action="store_true",
                        help="salida JSON puro por stdout (avisos van a stderr)")
    parser.add_argument("--paso-a-paso", dest="paso_a_paso", action="store_true",
                        help="muestra la inferencia ciclo por ciclo")
    parser.add_argument("--grafo", metavar="RUTA",
                        help="exporta el grafo de inferencia (.dot; .png/.svg "
                             "si graphviz está instalado). El de decisiones va "
                             "a RUTA con sufijo .decisiones")
    parser.add_argument("--grafo-decisiones", metavar="RUTA",
                        help="exporta el grafo de decisiones a otra ruta")
    parser.add_argument("--detalle", action="store_true",
                        help="incluye forma lógica y etiqueta interna de cada regla")
    return parser


def _cargar_fuente(agente, args, entradas):
    """Carga los hechos pedidos en el agente. Devuelve el título del reporte."""
    if args.caso is not None:
        agente.cargar_caso(args.caso)
        return CASOS[args.caso]["titulo"]
    if args.texto:
        parseo = agente.cargar_texto(args.texto)
        if not args.json:
            imprimir_parseo(parseo)
        return f'Consulta en lenguaje natural: "{args.texto}"'
    if args.interactivo:
        hechos = cargar_interactivo_completo()   # puede lanzar EntradaTerminada
        agente.cargar_marcos(hechos)
        if not args.json:
            marcos = [h for h in hechos if type(h).__name__ != "HechoSimbolico"]
            if marcos:
                print("\nHechos ingresados (memoria de trabajo inicial):")
                for hecho in marcos:
                    print(f"  - {describir_hecho(hecho)}")
        return "Consulta con hechos del día (carga interactiva)"
    agente.cargar_hechos(entradas)
    return "Consulta con hechos del usuario"


def main(argv=None):
    """Punto de entrada de la CLI (`sbc` / `python -m motor_sbc.cli`)."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # tildes en Windows
    except Exception:
        pass
    args = construir_parser().parse_args(argv)
    entradas = aplanar_entradas(args.hechos)

    if args.caso is None and not entradas and not args.interactivo and not args.texto:
        if args.json or args.grafo or args.grafo_decisiones \
                or args.paso_a_paso or args.detalle:
            print("[sbc] Sin fuente de hechos se abre el REPL "
                  "(los flags de salida no aplican ahí).", file=sys.stderr)
        from .repl import bucle_repl   # import perezoso: repl importa este módulo
        bucle_repl()
        return 0

    agente = AgenteSBC()
    try:
        titulo = _cargar_fuente(agente, args, entradas)
    except EntradaTerminada:
        print("\n(entrada interrumpida)", file=sys.stderr)
        return 0
    except KeyboardInterrupt:
        print("\n(interrumpido)", file=sys.stderr)
        return 0

    resultado = agente.consultar()

    if args.grafo or args.grafo_decisiones:
        archivos, avisos = exportar_grafos(resultado, args.grafo,
                                         args.grafo_decisiones)
    else:
        archivos, avisos = [], []

    if args.json:
        # stdout queda reservado al JSON puro: todo aviso va a stderr.
        for ruta in archivos:
            print(f"[grafo] {ruta}", file=sys.stderr)
        for aviso in avisos:
            print(f"[aviso] {aviso}", file=sys.stderr)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        imprimir_resultado(resultado, titulo=titulo, detalle=args.detalle,
                           paso_a_paso=args.paso_a_paso)
        for ruta in archivos:
            print(f"\nGrafo exportado: {ruta}")
        for aviso in avisos:
            print(f"\n[AVISO] {aviso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
