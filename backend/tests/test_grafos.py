"""Tests de los grafos de inferencia y decisión."""

import unittest

from motor_sbc import AgenteSBC
from motor_sbc.grafos import REGLAS_FORMAL, a_dot, construir_grafos


def aristas_de(grafo):
    return {(a["origen"], a["destino"]) for a in grafo["aristas"]}


class TestGrafos(unittest.TestCase):
    def test_tabla_formal_cubre_las_30_reglas(self):
        self.assertEqual(sorted(REGLAS_FORMAL), list(range(1, 31)))

    def test_grafo_inferencia_caso1(self):
        agente = AgenteSBC()
        agente.cargar_caso(1)
        r = agente.consultar()
        grafo = r["grafos"]["inferencia"]
        esperadas = {
            ("M", "R5"), ("R5", "N"),
            ("M", "R6"), ("R6", "O"), ("R6", "P"),
            ("W", "R10"), ("R10", "X"),
        }
        self.assertTrue(esperadas.issubset(aristas_de(grafo)))
        # las reglas tienen ciclo creciente
        ciclos = {n["id"]: n["ciclo"] for n in grafo["nodos"] if n["tipo"] == "regla"}
        self.assertLess(ciclos["R5"], ciclos["R6"])
        self.assertLess(ciclos["R6"], ciclos["R10"])

    def test_grafo_inferencia_caso3_incluye_r1_y_r27(self):
        agente = AgenteSBC()
        agente.cargar_caso(3)
        r = agente.consultar()
        grafo = r["grafos"]["inferencia"]
        ids = {n["id"] for n in grafo["nodos"]}
        self.assertIn("R1", ids)
        self.assertIn("R27", ids)
        self.assertIn(("BC", "R27"), aristas_de(grafo))
        self.assertIn(("R27", "BH"), aristas_de(grafo))

    def test_grafo_decisiones_caso2_llega_a_acciones(self):
        agente = AgenteSBC()
        agente.cargar_caso(2)
        r = agente.consultar()
        grafo = r["grafos"]["decisiones"]
        ids = {n["id"] for n in grafo["nodos"]}
        # U y V son acciones deducidas; su cadena Q,R,S -> R7 -> T -> R8/R9 debe estar
        self.assertIn("U", ids)
        self.assertIn("V", ids)
        self.assertIn("R7", ids)
        self.assertIn("T", ids)
        self.assertIn("Q", ids)

    def test_replay_recorta_por_ciclo(self):
        agente = AgenteSBC()
        agente.cargar_caso(1)
        r = agente.consultar()
        grafo = r["grafos"]["inferencia"]
        dot1 = a_dot(grafo, hasta_ciclo=1)
        self.assertIn('"R5"', dot1)
        self.assertNotIn('"R6"', dot1)
        dot3 = a_dot(grafo, hasta_ciclo=3)
        self.assertIn('"R10"', dot3)

    def test_dot_es_valido_estructuralmente(self):
        agente = AgenteSBC()
        agente.cargar_caso(1)
        dot = a_dot(agente.consultar()["grafos"]["inferencia"])
        self.assertTrue(dot.startswith("digraph"))
        self.assertTrue(dot.rstrip().endswith("}"))
        self.assertIn("rankdir=LR", dot)

    def test_consistencia_tabla_formal_con_motor(self):
        """Las conclusiones de la tabla coinciden con lo que el motor deduce."""
        import contextlib, io
        from motor_sbc.marcos import HechoSimbolico, DICCIONARIO_PROPOSICIONES
        escenarios = {
            1: ["A"], 4: ["I", "J"], 7: ["Q", "R", "S"], 17: ["AJ"], 18: ["AL", "AM"],
            22: ["AU"], 26: ["BC", "BD"], 27: ["BC", "BF", "BG"],
        }
        for regla, premisas in escenarios.items():
            with self.subTest(regla=regla):
                agente = AgenteSBC()
                agente.cargar_hechos(premisas)
                r = agente.consultar()
                self.assertIn(regla, r["reglas_disparadas"])
                for conclusion in REGLAS_FORMAL[regla]["conclusiones"]:
                    self.assertIn(conclusion, r["memoria"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
