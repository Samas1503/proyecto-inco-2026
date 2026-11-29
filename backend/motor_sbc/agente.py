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
from .lenguaje import describir, normalizar, parsear, resolver_codigo  # noqa: F401  (re-export)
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
        self._encadenar_reglas_custom(steps)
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

    # ------------------------------------------------------------------
    # Reglas custom (post-cadena, ver docstring del método)
    # ------------------------------------------------------------------
    @staticmethod
    def _paso_traza_custom(regla, deduce):
        """Paso de traza de una regla custom, en el formato de R1..R30.

        El campo `regla` es el string "C<id>" (contrato: el frontend ya
        fue avisado de que no siempre es int); `custom: true` y la
        descripción editable viajan en el paso para la UI.
        """
        rid = f"C{regla['id']}"
        antecedentes = list(regla["antecedentes"])
        consecuentes = list(regla["consecuentes"])
        premisa = " y ".join(f"{describir(a)} ({a})" for a in antecedentes)
        conclusion = regla.get("descripcion") or " y ".join(
            f"{describir(c)} ({c})" for c in consecuentes)
        return dict(
            regla=rid,
            etiqueta=f"R_{rid}",
            premisa=premisa,
            conclusion=conclusion,
            formal=" ∧ ".join(antecedentes)
                   + " → " + " ∧ ".join(consecuentes),
            tipo="sugerencia",
            deduce=tuple(deduce),
            custom=True,
            antecedentes=antecedentes,
            descripcion=regla.get("descripcion") or "",
            salience=int(regla.get("salience") or 0),
        )

    def _encadenar_reglas_custom(self, steps=MAX_DISPAROS):
        """Post-cadena de punto fijo con las reglas custom activas.

        Diseño: las reglas custom NO se inyectan en la red de Experta en
        runtime (cirugía frágil de sus patrones compilados). Se evalúan
        como una capa de encadenamiento booleano AND sobre la memoria
        resultante del motor experta — semánticamente equivalente para
        reglas AND positivas:

        - dispara cuando TODOS sus antecedentes están en memoria;
        - aporta los consecuentes que falten: no dispara si TODOS sus
          consecuentes ya están presentes (análogo a las guardas NOT de
          R1..R30, pero completando el conjunto en vez de exigirlo vacío);
        - cada regla dispara una única vez por consulta (monotonía);
        - orden entre custom: salience descendente, luego id ascendente.

        Si un consecuente custom habilita reglas del motor base, se
        relanza ``motor.run()`` (Experta reanuda la agenda con los hechos
        nuevos) y se itera hasta punto fijo global base <-> custom.

        Degradación segura: si la capa de persistencia falla, la consulta
        continúa sin reglas custom (el historial nunca rompe una consulta).
        """
        try:
            reglas = historial.listar_reglas_custom(solo_activas=True)
        except Exception:
            return
        if not reglas:
            return
        orden = sorted(reglas,
                       key=lambda r: (-int(r.get("salience") or 0), r["id"]))
        disparadas = set()    # cada regla custom dispara una sola vez
        memoria = set(self.proposiciones_en_memoria())
        while ESTADO.disparos < steps:
            disparo_alguna = False
            for regla in orden:
                rid = f"C{regla['id']}"
                if rid in disparadas:
                    continue
                if not all(a in memoria for a in regla["antecedentes"]):
                    continue
                if all(c in memoria for c in regla["consecuentes"]):
                    continue   # guarda NOT: nada nuevo que aportar
                nuevos = [c for c in regla["consecuentes"] if c not in memoria]
                for codigo in nuevos:
                    meta = DICCIONARIO_PROPOSICIONES.get(codigo, {})
                    self._declarar([HechoSimbolico(
                        codigo=codigo, desc=meta.get("desc", codigo),
                        valor=True)])
                    memoria.add(codigo)
                disparadas.add(rid)
                disparo_alguna = True
                ESTADO.disparos += 1
                ESTADO.traza.append(self._paso_traza_custom(regla, nuevos))
            if not disparo_alguna:
                break
            # Los hechos declarados pueden habilitar reglas R1..R30 no
            # disparadas: se relanza el motor base (reanuda su agenda) y
            # se refresca la memoria para la siguiente ronda de customs.
            with contextlib.redirect_stdout(io.StringIO()):
                self.motor.run(steps=steps)
            memoria = set(self.proposiciones_en_memoria())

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
