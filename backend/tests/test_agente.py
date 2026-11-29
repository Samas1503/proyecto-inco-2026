"""Tests de AgenteSBC: contrato consumido por CLI, REPL, API y frontend."""

import unittest

from motor_sbc import AgenteSBC


class TestAgenteSBC(unittest.TestCase):
    def test_caso1_resultado_estructurado(self):
        agente = AgenteSBC()
        agente.cargar_caso(1)
        r = agente.consultar()
        self.assertEqual(r["reglas_disparadas"], [5, 6, 10])
        self.assertEqual(r["deducidas"], ["N", "O", "P", "X"])
        self.assertIn("grafos", r)
        self.assertIn("inferencia", r["grafos"])
        self.assertIn("decisiones", r["grafos"])
        self.assertFalse(r["tope_alcanzado"])

    def test_caso3_tiene_alerta(self):
        agente = AgenteSBC()
        agente.cargar_caso(3)
        r = agente.consultar()
        self.assertEqual(r["reglas_disparadas"], [1, 27])
        self.assertEqual(len(r["alertas"]), 1)
        self.assertEqual(r["alertas"][0]["regla"], 27)

    def test_cargar_hechos_por_codigo_y_alias(self):
        agente = AgenteSBC()
        cargados = agente.cargar_hechos(["m", "Familia", "bc", "entrada_invalida"])
        self.assertIn("M", cargados)
        self.assertIn("W", cargados)
        self.assertIn("BC", cargados)
        self.assertIn("entrada_invalida", agente.no_reconocidos)
        r = agente.consultar()
        self.assertIn(5, r["reglas_disparadas"])
        self.assertIn(10, r["reglas_disparadas"])

    def test_hechos_acumulativos_y_reinicio(self):
        agente = AgenteSBC()
        agente.cargar_hechos(["M"])
        agente.cargar_hechos(["W"])
        self.assertEqual(agente.iniciales, ["M", "W"])
        agente.reiniciar()
        self.assertEqual(agente.iniciales, [])
        r = agente.consultar()
        self.assertEqual(r["traza"], [])

    def test_resultado_es_serializable_json(self):
        import json
        agente = AgenteSBC()
        agente.cargar_caso(2)
        json.dumps(agente.consultar())   # no debe lanzar excepción

    def test_explicar_regla(self):
        info = AgenteSBC.explicar_regla(27)
        self.assertIn("domingo", info["premisa"])
        self.assertIsNone(AgenteSBC.explicar_regla(99))


if __name__ == "__main__":
    unittest.main(verbosity=2)
