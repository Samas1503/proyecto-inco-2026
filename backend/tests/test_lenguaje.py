"""Tests del intérprete de lenguaje natural (motor_sbc/lenguaje.py).

Cubre el scanner greedy longest-match global, la detección de negación,
las implicaciones triviales y la integración con AgenteSBC.cargar_texto.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from motor_sbc.agente import AgenteSBC  # noqa: E402
from motor_sbc.lenguaje import parsear, resolver_codigo  # noqa: E402


class TestParseoBasico(unittest.TestCase):
    def test_frio_y_familias(self):
        p = parsear("Hoy hace frío y vienen familias con niños, ¿qué recomendás?")
        self.assertEqual(p["codigos"], ["M", "W"])

    def test_quincena_calor_grupos(self):
        p = parsear("es quincena, hace calor y tengo reservas de grupos grandes de jóvenes")
        for codigo in ("Q", "R", "S", "Y"):
            self.assertIn(codigo, p["codigos"])

    def test_tildes_y_puntuacion_no_importan(self):
        p = parsear("¡QUÉ FRÍO! ¿Vienen familias?")
        self.assertIn("M", p["codigos"])
        self.assertIn("W", p["codigos"])

    def test_texto_sin_hechos_devuelve_vacio(self):
        p = parsear("buenas tardes, ¿cómo andan por acá?")
        self.assertEqual(p["codigos"], [])
        self.assertEqual(p["negados"], [])


class TestLongestMatch(unittest.TestCase):
    def test_domingo_por_la_tarde_gana_a_domingo_corto(self):
        # "es domingo" (len 2) no debe robar el match largo "domingo por la tarde" (len 4)
        p = parsear("es domingo por la tarde")
        self.assertIn("BF", p["codigos"])

    def test_implicacion_domingo(self):
        # BF implica B: el día es domingo (como hace el marco de contexto)
        p = parsear("es domingo por la tarde")
        self.assertIn("B", p["codigos"])
        implicados = [e for e in p["reconocidos"] if e.get("implicado")]
        self.assertTrue(any(e["codigo"] == "B" for e in implicados))

    def test_carne_esta_oscura_es_BI_no_AU(self):
        p = parsear("la carne está oscura")
        self.assertIn("BI", p["codigos"])
        self.assertNotIn("AU", p["codigos"])   # los tokens ya los consumió BI


class TestNegacion(unittest.TestCase):
    def test_negacion_descarta_hecho(self):
        p = parsear("no hace frío pero hay sol")
        self.assertNotIn("M", p["codigos"])
        self.assertIn("R", p["codigos"])
        self.assertTrue(any(n["codigo"] == "M" for n in p["negados"]))

    def test_negador_consumido_por_match_no_niega(self):
        # "no tengo" es una frase de crisis (BC): el "no" pertenece al match
        # y no debe invalidar a "carne" que viene después
        p = parsear("no tengo carne")
        self.assertIn("BC", p["codigos"])
        self.assertIn("AU", p["codigos"])
        self.assertEqual(p["negados"], [])

    def test_negador_fuera_de_ventana_no_niega(self):
        p = parsear("no hace frío y además muchas cosas pasan pero hay sol")
        self.assertIn("R", p["codigos"])


class TestResolverCodigo(unittest.TestCase):
    def test_codigo_formal(self):
        self.assertEqual(resolver_codigo("M"), "M")
        self.assertEqual(resolver_codigo("bc"), "BC")

    def test_alias_y_underscores(self):
        self.assertEqual(resolver_codigo("frio"), "M")
        self.assertEqual(resolver_codigo("fin_de_semana"), "A")

    def test_no_reconocido(self):
        self.assertIsNone(resolver_codigo("xyzzy"))


class TestIntegracionAgente(unittest.TestCase):
    def test_cargar_texto_crisis_domingo(self):
        agente = AgenteSBC()
        parseo = agente.cargar_texto(
            "es domingo por la tarde, las carnicerías están cerradas y no tengo carne")
        for codigo in ("BF", "BG", "BC", "B"):
            self.assertIn(codigo, parseo["codigos"])
        resultado = agente.consultar()
        self.assertIn(27, resultado["reglas_disparadas"])   # alerta de crisis
        self.assertIn("parseo", resultado)                  # transparencia en el resultado

    def test_cargar_texto_frio_familia_reproduce_caso1(self):
        agente = AgenteSBC()
        agente.cargar_texto("hace frío y vienen familias")
        resultado = agente.consultar()
        self.assertEqual(resultado["reglas_disparadas"], [5, 6, 10])
        for codigo in ("N", "O", "P", "X"):
            self.assertIn(codigo, resultado["deducidas"])

    def test_reiniciar_limpia_parseo(self):
        agente = AgenteSBC()
        agente.cargar_texto("hace frío")
        agente.reiniciar()
        self.assertIsNone(agente.ultimo_parseo)
        resultado = agente.consultar()
        self.assertNotIn("parseo", resultado)


if __name__ == "__main__":
    unittest.main()
