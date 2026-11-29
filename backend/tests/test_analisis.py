"""Tests de motor_sbc.analisis (validador de reglas custom), de la
persistencia CRUD en historial, de la post-cadena en AgenteSBC y de los
endpoints /reglas* de la API.

La base de historial se aísla por test (patrón de test_api.py): se parcha
motor_sbc.historial.DB_PATH a un archivo temporal para que el CRUD y la
post-cadena operen sobre una base vacía.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault(
    "SBC_HISTORIAL_DB",
    str(Path(tempfile.mkdtemp(prefix="sbc_analisis_test_")) / "historial.db"),
)

from fastapi.testclient import TestClient

from motor_sbc import AgenteSBC, historial
from motor_sbc.agente import CASOS
from motor_sbc.analisis import (
    EXCLUSIONES_MUTUAS,
    OPOSICIONES,
    _corpus_escenarios,
    _simular,
    analizar_regla,
)
from motor_sbc.api import app
from motor_sbc.grafos import REGLAS_FORMAL
from motor_sbc.preguntas import proposiciones_de_entrada


def _tipos(lista):
    return {(item["tipo"], item.get("regla")) for item in lista}


class TestTablasDeDominio(unittest.TestCase):
    """Higiene de las tablas curadas: consistencia con diccionario, reglas
    y casos formales (que deben seguir siendo escenarios posibles)."""

    def test_todos_los_codigos_existen(self):
        from motor_sbc.marcos import DICCIONARIO_PROPOSICIONES
        for par in EXCLUSIONES_MUTUAS | OPOSICIONES:
            for codigo in par:
                self.assertIn(codigo, DICCIONARIO_PROPOSICIONES)

    def test_ningun_caso_formal_tiene_excluyentes(self):
        for numero, caso in CASOS.items():
            for par in EXCLUSIONES_MUTUAS:
                self.assertFalse(
                    par <= set(caso["iniciales"]),
                    f"caso {numero} contiene el par excluyente {sorted(par)}")

    def test_reglas_formales_no_concluyen_excluyentes_juntos(self):
        for numero, regla in REGLAS_FORMAL.items():
            for par in EXCLUSIONES_MUTUAS:
                self.assertFalse(
                    par <= set(regla["conclusiones"]),
                    f"R{numero} concluye el par excluyente {sorted(par)}")

    def test_be_bh_es_el_par_canonico(self):
        self.assertIn(frozenset({"BE", "BH"}), OPOSICIONES)


class TestErroresDuros(unittest.TestCase):
    def test_codigo_inexistente(self):
        r = analizar_regla(["M", "ZZ"], ["N"])
        self.assertFalse(r["valida"])
        self.assertEqual(r["impacto"]["veredicto"], "invalida")
        self.assertTrue(any("ZZ" in e for e in r["errores"]))

    def test_listas_vacias(self):
        r = analizar_regla([], [])
        self.assertFalse(r["valida"])
        self.assertTrue(any("antecedentes" in e for e in r["errores"]))
        self.assertTrue(any("consecuentes" in e for e in r["errores"]))

    def test_tautologia_consecuente_en_antecedente(self):
        r = analizar_regla(["M", "N"], ["N"])
        self.assertFalse(r["valida"])
        self.assertTrue(any("tautología" in e or "N" in e for e in r["errores"]))

    def test_insatisfacible_frio_y_tipo_cliente(self):
        # W (familia) e Y (jóvenes) son valores excluyentes del mismo slot.
        r = analizar_regla(["W", "Y"], ["T"])
        self.assertFalse(r["valida"])
        self.assertTrue(any("insatisfacible" in e for e in r["errores"]))
        self.assertIn(("insatisfacible", None), _tipos(r["contradicciones"]))

    def test_insatisfacible_productos_distintos(self):
        r = analizar_regla(["AA", "AU"], ["AB"])
        self.assertFalse(r["valida"])
        self.assertTrue(any("insatisfacible" in e for e in r["errores"]))

    def test_contrato_devuelve_las_claves(self):
        r = analizar_regla(["M"], ["N"])
        for clave in ("errores", "contradicciones", "solapamientos",
                      "impacto", "valida"):
            self.assertIn(clave, r)
        for clave in ("veredicto", "resumen", "escenarios_simulados",
                      "decisiones_antes", "decisiones_despues",
                      "conflictos_antes", "conflictos_despues",
                      "escenarios_nuevos_con_decision", "habilita_reglas",
                      "nunca_dispara", "razones"):
            self.assertIn(clave, r["impacto"])


class TestContradicciones(unittest.TestCase):
    def test_oposicion_directa_patron_r26_r27(self):
        """Candidata con antecedente de R26 que concluye lo opuesto.

        {BC,BD} -> BH copia el antecedente de R26 ({BC,BD} -> BE) pero
        concluye la acción opuesta (dar de baja vs comprar de urgencia):
        el patrón del deadlock documentado en docs/06§6.
        """
        r = analizar_regla(["BC", "BD"], ["BH"])
        self.assertTrue(r["valida"])   # es coherente formalmente: se alerta
        tipos = _tipos(r["contradicciones"])
        self.assertIn(("oposicion_directa", 26), tipos)
        self.assertEqual(r["impacto"]["veredicto"], "empeora")

    def test_antecedente_de_r27_con_conclusion_opuesta(self):
        """{BC,BF,BG} -> BE: antecedente de R27, conclusión de R26."""
        r = analizar_regla(["BC", "BF", "BG"], ["BE"])
        tipos = _tipos(r["contradicciones"])
        self.assertIn(("oposicion_directa", 27), tipos)
        self.assertEqual(r["impacto"]["veredicto"], "empeora")

    def test_conflicto_acciones_codisparo_posible(self):
        """Candidata que puede co-disparar con una regla opuesta sin
        subsumirla: {BD,BF,BG} -> BH puede coincidir con R26 cuando
        además haya BC (escenario BC+BD+BF+BG del deadlock)."""
        r = analizar_regla(["BD", "BF", "BG"], ["BH"])
        tipos = _tipos(r["contradicciones"])
        self.assertIn(("conflicto_acciones", 26), tipos)

    def test_ciclo_el_consecuente_realimenta_el_antecedente(self):
        """{AW} -> {AU}: R22 (AU -> AV,AW) regenera el antecedente AW."""
        r = analizar_regla(["AW"], ["AU"])
        tipos = _tipos(r["contradicciones"])
        self.assertIn(("ciclo", 22), tipos)
        self.assertEqual(r["impacto"]["veredicto"], "empeora")

    def test_regla_coherente_sin_contradicciones(self):
        r = analizar_regla(["J"], ["AG"])
        self.assertEqual(r["contradicciones"], [])


class TestSolapamientos(unittest.TestCase):
    def test_identica_a_r5(self):
        r = analizar_regla(["M"], ["N"])
        self.assertIn(("identica", 5), _tipos(r["solapamientos"]))
        self.assertEqual(r["impacto"]["veredicto"], "neutro")

    def test_subsumida_por_r5(self):
        # {M,W} -> N: R5 ({M} -> N) dispara siempre y concluye lo mismo.
        r = analizar_regla(["M", "W"], ["N"])
        self.assertIn(("subsumida", 5), _tipos(r["solapamientos"]))

    def test_subsume_a_r5_y_r6(self):
        # {M} -> {N,O,P}: dispara en todo escenario de R5/R6 y concluye más.
        r = analizar_regla(["M"], ["N", "O", "P"])
        tipos = _tipos(r["solapamientos"])
        self.assertIn(("subsume", 5), tipos)
        self.assertIn(("subsume", 6), tipos)

    def test_mismo_consecuente_informativo(self):
        r = analizar_regla(["Y"], ["N"])
        self.assertIn(("mismo_consecuente", 5), _tipos(r["solapamientos"]))


class TestImpactoSimulado(unittest.TestCase):
    def test_corpus_completo(self):
        # 31 singles + pares compatibles + casos formales (ternas únicas).
        escenarios = _corpus_escenarios()
        self.assertGreaterEqual(len(escenarios), 480)
        entradas = set(proposiciones_de_entrada())
        for escenario in escenarios:
            for par in EXCLUSIONES_MUTUAS:
                self.assertFalse(par <= escenario)

    def test_mini_motor_reproduce_casos_formales(self):
        """Validación del encadenador booleano contra las trazas conocidas."""
        for iniciales, esperadas in (
                ({"M", "W"}, {5, 6, 10}),
                ({"Q", "R", "S"}, {7, 8, 9}),
                ({"BC", "BF", "BG"}, {1, 27})):
            memoria, disparadas = _simular(iniciales)
            self.assertEqual(set(disparadas), esperadas, iniciales)

    def test_mejora_escenario_muerto(self):
        """J sola no dispara nada: {J} -> {AG} cubre escenarios muertos."""
        r = analizar_regla(["J"], ["AG"])
        self.assertEqual(r["impacto"]["veredicto"], "mejora")
        self.assertGreater(r["impacto"]["escenarios_nuevos_con_decision"], 0)
        self.assertEqual(r["impacto"]["conflictos_antes"],
                         r["impacto"]["conflictos_despues"])
        self.assertGreater(r["impacto"]["decisiones_despues"],
                           r["impacto"]["decisiones_antes"])

    def test_conflicto_se_cuenta_en_simulacion(self):
        """{BC,BD} -> BH agrega la acción opuesta a BE en el escenario
        del deadlock: la métrica de conflictos sube."""
        r = analizar_regla(["BC", "BD"], ["BH"])
        self.assertGreater(r["impacto"]["conflictos_despues"],
                           r["impacto"]["conflictos_antes"])

    def test_nunca_dispara_es_neutro(self):
        # Cuatro antecedentes: ningún escenario del corpus los reúne.
        r = analizar_regla(["A", "B", "I", "J"], ["AG"])
        self.assertTrue(r["impacto"]["nunca_dispara"])
        self.assertEqual(r["impacto"]["veredicto"], "neutro")

    def test_habilita_reglas_alimentadas(self):
        # {Q} -> {T}: T es premisa de R8 y R9 (la cadena se profundiza).
        r = analizar_regla(["Q"], ["T"])
        self.assertEqual(r["impacto"]["habilita_reglas"], [8, 9])
        self.assertEqual(r["impacto"]["veredicto"], "mejora")

    def test_veredicto_mixto(self):
        # {J} -> {K}: cubre escenarios muertos pero K contradice C/D de R1
        # en escenarios de fin de semana.
        r = analizar_regla(["J"], ["K"])
        self.assertEqual(r["impacto"]["veredicto"], "mixto")
        self.assertGreater(r["impacto"]["escenarios_nuevos_con_decision"], 0)
        self.assertGreater(r["impacto"]["conflictos_despues"],
                           r["impacto"]["conflictos_antes"])

    def test_razones_y_resumen_en_espanol(self):
        r = analizar_regla(["J"], ["AG"])
        self.assertIsInstance(r["impacto"]["resumen"], str)
        self.assertTrue(r["impacto"]["razones"])
        self.assertTrue(all(isinstance(x, str) for x in r["impacto"]["razones"]))


class TestCRUDPersistencia(unittest.TestCase):
    """CRUD de reglas custom en historial (sqlite aislado por test)."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.db = Path(self._tmpdir.name) / "historial.db"
        parche = mock.patch("motor_sbc.historial.DB_PATH", self.db)
        parche.start()
        self.addCleanup(parche.stop)

    def test_crear_y_listar(self):
        rid = historial.crear_regla_custom(
            ["J"], ["AG"], descripcion="competencia alta -> pago flexible",
            salience=3)
        reglas = historial.listar_reglas_custom()
        self.assertEqual(len(reglas), 1)
        regla = reglas[0]
        self.assertEqual(regla["id"], rid)
        self.assertEqual(regla["antecedentes"], ["J"])
        self.assertEqual(regla["consecuentes"], ["AG"])
        self.assertEqual(regla["descripcion"], "competencia alta -> pago flexible")
        self.assertEqual(regla["salience"], 3)
        self.assertTrue(regla["activa"])
        self.assertIsInstance(regla["ts"], float)

    def test_desactivar_es_borrado_logico(self):
        rid = historial.crear_regla_custom(["J"], ["AG"])
        self.assertTrue(historial.desactivar_regla_custom(rid))
        self.assertEqual(historial.listar_reglas_custom(solo_activas=True), [])
        todas = historial.listar_reglas_custom()
        self.assertEqual(len(todas), 1)
        self.assertFalse(todas[0]["activa"])
        # doble desactivación: la fila existe pero ya está inactiva
        self.assertFalse(historial.desactivar_regla_custom(rid))
        self.assertFalse(historial.desactivar_regla_custom(999))


class TestPostCadenaAgente(unittest.TestCase):
    """Ejecución de reglas custom en AgenteSBC.consultar (post-cadena)."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        parche = mock.patch(
            "motor_sbc.historial.DB_PATH",
            Path(self._tmpdir.name) / "historial.db",
        )
        parche.start()
        self.addCleanup(parche.stop)

    def test_regla_custom_dispara_y_aparece_en_traza(self):
        rid = historial.crear_regla_custom(["J"], ["AG"])
        agente = AgenteSBC()
        agente.cargar_hechos(["J"])
        r = agente.consultar()
        self.assertIn(f"C{rid}", r["reglas_disparadas"])
        self.assertIn("AG", r["deducidas"])
        paso = next(p for p in r["traza"] if p["regla"] == f"C{rid}")
        self.assertTrue(paso["custom"])
        self.assertEqual(paso["etiqueta"], f"R_C{rid}")
        self.assertEqual(paso["antecedentes"], ["J"])
        self.assertEqual(paso["deduce"], ("AG",))

    def test_cascada_custom_alimenta_reglas_base(self):
        """{Q} -> {T}: la post-cadena declara T y el motor base reanuda
        su agenda disparando R8 y R9 (U, V)."""
        rid = historial.crear_regla_custom(["Q"], ["T"])
        agente = AgenteSBC()
        agente.cargar_hechos(["Q"])
        r = agente.consultar()
        self.assertEqual(r["reglas_disparadas"], [f"C{rid}", 8, 9])
        self.assertEqual(r["deducidas"], ["T", "U", "V"])

    def test_grafo_incluye_regla_custom(self):
        rid = historial.crear_regla_custom(["J"], ["AG"])
        agente = AgenteSBC()
        agente.cargar_hechos(["J"])
        grafo = agente.consultar()["grafos"]["inferencia"]
        ids = {n["id"] for n in grafo["nodos"]}
        self.assertIn(f"C{rid}", ids)
        aristas = {(a["origen"], a["destino"]) for a in grafo["aristas"]}
        self.assertIn(("J", f"C{rid}"), aristas)
        self.assertIn((f"C{rid}", "AG"), aristas)
        nodo = next(n for n in grafo["nodos"] if n["id"] == f"C{rid}")
        self.assertTrue(nodo["custom"])

    def test_regla_desactivada_no_dispara(self):
        rid = historial.crear_regla_custom(["J"], ["AG"])
        historial.desactivar_regla_custom(rid)
        agente = AgenteSBC()
        agente.cargar_hechos(["J"])
        r = agente.consultar()
        self.assertNotIn(f"C{rid}", r["reglas_disparadas"])
        self.assertNotIn("AG", r["deducidas"])

    def test_degradacion_segura_si_db_falla(self):
        with mock.patch.object(
                historial, "listar_reglas_custom",
                side_effect=RuntimeError("db caída")):
            agente = AgenteSBC()
            agente.cargar_hechos(["M", "W"])
            r = agente.consultar()
        self.assertEqual(r["reglas_disparadas"], [5, 6, 10])
        self.assertEqual(r["deducidas"], ["N", "O", "P", "X"])

    def test_estadisticas_no_rompen_con_claves_custom(self):
        rid = historial.crear_regla_custom(["J"], ["AG"])
        agente = AgenteSBC()
        agente.cargar_hechos(["J"])
        agente.consultar()   # registra reglas ["C<rid>"] en el historial
        stats = historial.estadisticas_reglas()
        self.assertIn(f"C{rid}", stats)
        self.assertEqual(stats[f"C{rid}"]["disparos"], 1)


class TestEndpointsReglas(unittest.TestCase):
    """Contrato fijo de /reglas/validar, /reglas, /reglas/custom."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        parche = mock.patch(
            "motor_sbc.historial.DB_PATH",
            Path(self._tmpdir.name) / "historial.db",
        )
        parche.start()
        self.addCleanup(parche.stop)

    # -- POST /reglas/validar --
    def test_validar_devuelve_contrato_completo(self):
        r = self.client.post("/reglas/validar",
                             json={"antecedentes": ["BC", "BD"],
                                   "consecuentes": ["BH"],
                                   "descripcion": "contradice R26",
                                   "salience": 0})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("errores", data)
        self.assertIn("contradicciones", data)
        self.assertIn("solapamientos", data)
        self.assertIn("impacto", data)
        self.assertIn("valida", data)
        self.assertTrue(data["valida"])
        self.assertEqual(data["impacto"]["veredicto"], "empeora")

    def test_validar_sin_campos_422(self):
        for body in ({}, {"antecedentes": ["M"]},
                     {"antecedentes": "M", "consecuentes": ["N"]},
                     {"antecedentes": ["M"], "consecuentes": "N"}):
            r = self.client.post("/reglas/validar", json=body)
            self.assertEqual(r.status_code, 422, body)

    # -- POST /reglas --
    def test_crear_regla_valida_201(self):
        r = self.client.post("/reglas",
                             json={"antecedentes": ["J"],
                                   "consecuentes": ["AG"],
                                   "descripcion": "pago flexible"})
        self.assertEqual(r.status_code, 201)
        data = r.json()
        self.assertIn("id", data)
        self.assertIn("validacion", data)
        self.assertEqual(data["validacion"]["impacto"]["veredicto"], "mejora")

    def test_crear_regla_con_errores_422(self):
        for body in ({"antecedentes": ["W", "Y"], "consecuentes": ["T"]},
                     {"antecedentes": ["M"], "consecuentes": ["M"]},
                     {"antecedentes": ["XX"], "consecuentes": ["N"]},
                     {"antecedentes": [], "consecuentes": ["N"]}):
            r = self.client.post("/reglas", json=body)
            self.assertEqual(r.status_code, 422, body)
            self.assertIn("detail", r.json())

    def test_crear_no_persiste_si_invalida(self):
        r = self.client.post("/reglas",
                             json={"antecedentes": ["W", "Y"],
                                   "consecuentes": ["T"]})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(self.client.get("/reglas/custom").json()["reglas"], [])

    # -- GET /reglas/custom --
    def test_listar_custom(self):
        r = self.client.get("/reglas/custom")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"reglas": []})
        self.client.post("/reglas",
                         json={"antecedentes": ["J"],
                               "consecuentes": ["AG"],
                               "descripcion": "d", "salience": 2})
        reglas = self.client.get("/reglas/custom").json()["reglas"]
        self.assertEqual(len(reglas), 1)
        regla = reglas[0]
        for campo in ("id", "antecedentes", "consecuentes", "descripcion",
                      "salience", "ts", "activa"):
            self.assertIn(campo, regla)
        self.assertEqual(regla["antecedentes"], ["J"])
        self.assertTrue(regla["activa"])

    # -- DELETE /reglas/custom/{id} --
    def test_delete_custom(self):
        rid = self.client.post(
            "/reglas", json={"antecedentes": ["J"],
                             "consecuentes": ["AG"]}).json()["id"]
        r = self.client.delete(f"/reglas/custom/{rid}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"estado": "ok"})
        # Borrado lógico: sigue listada como inactiva
        reglas = self.client.get("/reglas/custom").json()["reglas"]
        self.assertFalse(reglas[0]["activa"])
        self.assertEqual(self.client.delete(f"/reglas/custom/{rid}").status_code,
                         404)

    def test_delete_inexistente_404(self):
        self.assertEqual(
            self.client.delete("/reglas/custom/999").status_code, 404)

    # -- /consultar con reglas custom end-to-end --
    def test_consultar_dispara_regla_custom(self):
        self.client.post("/reglas",
                         json={"antecedentes": ["J"],
                               "consecuentes": ["AG"]})
        r = self.client.post("/consultar", json={"hechos": ["J"]})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("C1", data["reglas_disparadas"])
        self.assertIn("AG", data["deducidas"])
        paso = next(p for p in data["traza"] if p["regla"] == "C1")
        self.assertTrue(paso["custom"])
        # El historial acepta la traza con "C1" (no exige int).
        self.assertIsInstance(data["consulta_id"], int)

    def test_historial_acepta_reglas_string(self):
        self.client.post("/reglas",
                         json={"antecedentes": ["J"],
                               "consecuentes": ["AG"]})
        self.client.post("/consultar", json={"hechos": ["J"]})
        r = self.client.get("/historial")
        self.assertEqual(r.status_code, 200)
        reglas = r.json()["consultas"][0]["reglas"]
        self.assertIn("C1", reglas)
        # estadísticas tampoco rompen con claves "C<id>"
        r = self.client.get("/estadisticas")
        self.assertEqual(r.status_code, 200)
        self.assertIn("C1", r.json()["reglas"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
