"""
AgenteSBC — capa de alto nivel para consultar el motor de inferencia.

Es el punto de entrada único que consumen todos los canales del sistema:
la CLI one-shot, el REPL, la API REST y el frontend Streamlit. Centraliza
la construcción del motor, la declaración de hechos, la ejecución y el
empaquetado estructurado del resultado (incluidos los grafos).

Uso típico:

    from motor_sbc import AgenteSBC

    agente = AgenteSBC()
    agente.cargar_caso(1)                    # o cargar_hechos(["M", "W"])
    resultado = agente.consultar()           # dict serializable a JSON

    resultado["traza"]             # pasos de la inferencia con justificación
    resultado["deducidas"]         # proposiciones nuevas en orden de aparición
    resultado["alertas"]           # pasos de tipo alerta (R27/R28)
    resultado["grafos"]            # {"inferencia": ..., "decisiones": ...}

El agente nunca imprime por stdout: la explicación se consume estructurada.
Las interfaces de consola (CLI/REPL) formatean la traza por su cuenta.
"""

import contextlib
import io
import unicodedata

from .explicacion import CATALOGO, ESTADO, activar_impresion, reiniciar as reiniciar_explicacion
from .lenguaje import normalizar, parsear, resolver_codigo  # noqa: F401  (re-export)
from .preguntas import sugerir_preguntas
from . import historial
from .grafos import construir_grafos
from .marcos import (
    DICCIONARIO_PROPOSICIONES,
    HechoSimbolico,
    cargar_caso_1,
    cargar_caso_2,
    cargar_caso_3,
)
from .motor_completo import MotorCompleto

MAX_DISPAROS = 500   # tope de seguridad contra bucles (ver docs/06)

CASOS = {
    1: {
        "titulo": "Caso 1: clima frío y público familiar",
        "loader": cargar_caso_1,
        "iniciales": ["M", "W"],
        "esperadas": ["N", "O", "P", "X"],
    },
    2: {
        "titulo": "Caso 2: quincena, sol y grupos grandes",
        "loader": cargar_caso_2,
        "iniciales": ["Q", "R", "S"],
        "esperadas": ["T", "U", "V"],
    },
    3: {
        "titulo": "Caso 3: crisis un domingo por la tarde",
        "loader": cargar_caso_3,
        "iniciales": ["BC", "BF", "BG"],
        "esperadas": ["BH"],
        "nota": "El motor completo también dispara R1 (el día es domingo) y deduce C y D.",
    },
}

class AgenteSBC:
    """Fachada de consulta del motor de inferencia unificado."""

    def __init__(self, incluir_grafos=True):
        self.incluir_grafos = incluir_grafos
        activar_impresion(False)   # el agente es librería: no imprime
        self.reiniciar()

    # ------------------------------------------------------------------
    # Estado y carga de hechos
    # ------------------------------------------------------------------
    def reiniciar(self):
        """Deja el agente como recién creado (memoria y traza vacías)."""
        self.motor = MotorCompleto()
        with contextlib.redirect_stdout(io.StringIO()):
            self.motor.reset()
        reiniciar_explicacion()
        self.iniciales = []
        self.no_reconocidos = []
        self.ultimo_parseo = None
        self._consultado = False

    def _declarar(self, hechos):
        with contextlib.redirect_stdout(io.StringIO()):
            for hecho in hechos:
                self.motor.declare(hecho)

    def cargar_caso(self, numero):
        """Carga uno de los tres casos formales. Devuelve los códigos iniciales."""
        numero = int(numero)
        if numero not in CASOS:
            raise ValueError(f"Caso inválido: {numero}. Disponibles: {sorted(CASOS)}")
        caso = CASOS[numero]
        with contextlib.redirect_stdout(io.StringIO()):
            hechos = caso["loader"]()   # los loaders imprimen un encabezado
        self._declarar(hechos)
        for codigo in caso["iniciales"]:
            if codigo not in self.iniciales:
                self.iniciales.append(codigo)
        return list(self.iniciales)

    def cargar_hechos(self, entradas):
        """Carga proposiciones por código o alias. Devuelve códigos cargados.

        entradas: iterable de strings ("M", "bc", "frio", "familia"...).
        Las entradas no reconocidas quedan en self.no_reconocidos.
        """
        cargados = []
        for entrada in entradas:
            if not str(entrada).strip():
                continue
            codigo = resolver_codigo(str(entrada))
            if codigo is None:
                if entrada not in self.no_reconocidos:
                    self.no_reconocidos.append(entrada)
                continue
            if codigo in self.iniciales:
                continue
            meta = DICCIONARIO_PROPOSICIONES[codigo]
            self._declarar([HechoSimbolico(codigo=codigo, desc=meta["desc"], valor=True)])
            self.iniciales.append(codigo)
            cargados.append(codigo)
        return cargados

    def cargar_texto(self, texto):
        """Interpreta texto libre en lenguaje natural y carga los hechos.

        Devuelve el dict de parseo (codigos, reconocidos, negados) para que
        la interfaz muestre con transparencia qué entendió el sistema.
        Los fragmentos negados NO se cargan; las implicaciones triviales
        (p.ej. domingo por la tarde -> domingo) sí.
        """
        parseo = parsear(texto)
        self.ultimo_parseo = parseo
        for entrada in parseo["reconocidos"]:
            codigo = entrada["codigo"]
            if codigo in self.iniciales:
                continue
            meta = DICCIONARIO_PROPOSICIONES[codigo]
            self._declarar([HechoSimbolico(codigo=codigo, desc=meta["desc"], valor=True)])
            self.iniciales.append(codigo)
        return parseo

    def cargar_marcos(self, hechos):
        """Declara hechos ya construidos (marcos y/o HechoSimbolico)."""
        self._declarar(hechos)
        for hecho in hechos:
            codigo = hecho.get("codigo") if hasattr(hecho, "get") else None
            if codigo and codigo not in self.iniciales:
                self.iniciales.append(codigo)
        return list(self.iniciales)

    # ------------------------------------------------------------------
    # Consulta
    # ------------------------------------------------------------------
    def consultar(self, steps=MAX_DISPAROS):
        """Ejecuta el encadenamiento hacia adelante y devuelve el resultado."""
        with contextlib.redirect_stdout(io.StringIO()):
            self.motor.run(steps=steps)
        self._consultado = True

        memoria = self.proposiciones_en_memoria()
        deducidas = [c for c in memoria if c not in self.iniciales]
        traza = list(ESTADO.traza)
        resultado = {
            "iniciales": list(self.iniciales),
            "no_reconocidos": list(self.no_reconocidos),
            "memoria": memoria,
            "deducidas": deducidas,
            "traza": traza,
            "reglas_disparadas": [p["regla"] for p in traza],
            "alertas": [p for p in traza if p.get("tipo") == "alerta"],
            "disparos": ESTADO.disparos,
            "tope_alcanzado": ESTADO.disparos >= steps,
        }
        if self.ultimo_parseo is not None:
            # consulta en lenguaje natural: transparencia de la interpretación
            resultado["parseo"] = self.ultimo_parseo

        # --- ciclo de mejora de la base de conocimiento ---
        # 1. preguntas del motor: cadenas casi completas sobre las que el
        #    usuario podría informar (metarazonamiento, ver preguntas.py)
        resultado["preguntas_sugeridas"] = sugerir_preguntas(
            memoria, resultado["reglas_disparadas"])
        # 2. certeza empírica por regla (feedback histórico, Laplace) y
        # 3. registro persistente de la consulta (una vez por consulta)
        resultado["certezas"] = {
            str(n): s for n, s in historial.estadisticas_reglas().items()}
        try:
            resultado["consulta_id"] = historial.registrar_consulta(
                resultado, fuente=self.ultimo_parseo and "texto" or "hechos",
                texto="")
        except Exception:
            pass   # el historial nunca debe romper una consulta
        if self.incluir_grafos:
            resultado["grafos"] = construir_grafos(self.iniciales, traza)
        return resultado

    def proposiciones_en_memoria(self):
        """Códigos simbólicos presentes en la memoria de trabajo, en orden."""
        codigos = []
        for fact_id in sorted(self.motor.facts):
            hecho = self.motor.facts[fact_id]
            codigo = hecho.get("codigo") if hasattr(hecho, "get") else None
            if codigo and codigo not in codigos:
                codigos.append(codigo)
        return codigos

    # ------------------------------------------------------------------
    # Explicación estática (sin ejecutar)
    # ------------------------------------------------------------------
    @staticmethod
    def explicar_regla(numero):
        """Devuelve la justificación registrada de una regla, o None."""
        try:
            numero = int(str(numero).upper().lstrip("R"))
        except ValueError:
            return None
        entrada = CATALOGO.get(numero)
        if entrada is None:
            return None
        return dict(entrada, numero=numero)

    @staticmethod
    def casos_disponibles():
        return {n: dict(caso, loader=None) for n, caso in CASOS.items()}

    @staticmethod
    def proposiciones():
        """Diccionario canónico código -> descripción/categoría."""
        return dict(DICCIONARIO_PROPOSICIONES)
