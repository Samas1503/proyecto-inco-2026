"""Tests de la API REST (motor_sbc.api) con fastapi.testclient.TestClient."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Base de historial aislada para la suite: historial.py liga DB_PATH al
# importarse, así que la variable de entorno tiene que definirse ANTES de
# importar motor_sbc.api (cuando este módulo es el primero en importar el
# paquete). Si otro test ya lo importó, los tests de historial además
# parchan historial.DB_PATH por test (ver TestHistorialYFeedback).
os.environ.setdefault(
    "SBC_HISTORIAL_DB",
    str(Path(tempfile.mkdtemp(prefix="sbc_api_test_")) / "historial.db"),
)

from fastapi.testclient import TestClient

from motor_sbc.api import app


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    # ------------------------------------------------------------------
    # /salud
    # ------------------------------------------------------------------
    def test_salud(self):
        r = self.client.get("/salud")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["estado"], "ok")
        self.assertEqual(data["motor"], "MotorCompleto")
        self.assertEqual(data["reglas"], 30)
        self.assertIn("version", data)

    # ------------------------------------------------------------------
    # POST /consultar
    # ------------------------------------------------------------------
    def test_consultar_por_codigos(self):
        r = self.client.post("/consultar", json={"hechos": ["M", "W"]})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["deducidas"], ["N", "O", "P", "X"])
        self.assertEqual(data["iniciales"], ["M", "W"])
        self.assertIn("grafos", data)
        self.assertIn("inferencia", data["grafos"])
        self.assertIn("decisiones", data["grafos"])
        ids = {n["id"] for n in data["grafos"]["inferencia"]["nodos"]}
        self.assertIn("R5", ids)

    def test_consultar_por_aliases(self):
        """Aliases en lenguaje casi natural producen el mismo resultado."""
        r = self.client.post("/consultar", json={"hechos": ["frio", "familia"]})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["iniciales"], ["M", "W"])
        self.assertEqual(data["deducidas"], ["N", "O", "P", "X"])
        self.assertEqual(data["reglas_disparadas"], [5, 6, 10])

    def test_consultar_lista_vacia_422(self):
        r = self.client.post("/consultar", json={"hechos": []})
        self.assertEqual(r.status_code, 422)
        self.assertIn("hechos", r.text)

    def test_consultar_sin_grafos(self):
        r = self.client.post(
            "/consultar", json={"hechos": ["M"], "incluir_grafos": False}
        )
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertNotIn("grafos", data)
        self.assertIn("N", data["deducidas"])

    # ------------------------------------------------------------------
    # POST /caso/{n}
    # ------------------------------------------------------------------
    def test_caso3_dispara_alerta_r27(self):
        r = self.client.post("/caso/3")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["reglas_disparadas"], [1, 27])
        self.assertTrue(any(a["regla"] == 27 for a in data["alertas"]))
        aristas = data["grafos"]["inferencia"]["aristas"]
        self.assertTrue(
            any(a["origen"] == "BC" and a["destino"] == "R27" for a in aristas)
        )

    def test_caso_inexistente_404(self):
        r = self.client.post("/caso/9")
        self.assertEqual(r.status_code, 404)

    # ------------------------------------------------------------------
    # GET /reglas
    # ------------------------------------------------------------------
    def test_reglas_catalogo_completo(self):
        r = self.client.get("/reglas")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data), 30)
        self.assertEqual({reg["numero"] for reg in data}, set(range(1, 31)))
        for reg in data:
            for campo in ("premisa", "conclusion", "formal", "tipo", "deduce"):
                self.assertIn(campo, reg)

    def test_regla_27_menciona_domingo(self):
        r = self.client.get("/reglas/27")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["numero"], 27)
        self.assertIn("domingo", data["premisa"])
        self.assertEqual(data["tipo"], "alerta")

    def test_regla_inexistente_404(self):
        r = self.client.get("/reglas/99")
        self.assertEqual(r.status_code, 404)

    # ------------------------------------------------------------------
    # GET /proposiciones y /casos
    # ------------------------------------------------------------------
    def test_proposiciones_contiene_m_y_bc(self):
        r = self.client.get("/proposiciones")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("M", data)
        self.assertIn("BC", data)
        for campo in ("desc", "categoria", "ranura", "valor"):
            self.assertIn(campo, data["M"])
            self.assertIn(campo, data["BC"])

    def test_casos_metadata(self):
        r = self.client.get("/casos")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data), 3)
        self.assertEqual({c["numero"] for c in data}, {1, 2, 3})
        for caso in data:
            self.assertIn("titulo", caso)
            self.assertIn("iniciales", caso)
            self.assertIn("esperadas", caso)

    # ------------------------------------------------------------------
    # Aislamiento entre consultas (estado global de proceso)
    # ------------------------------------------------------------------
    def test_consultas_consecutivas_no_se_contaminan(self):
        r1 = self.client.post("/consultar", json={"hechos": ["M", "W"]})
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["reglas_disparadas"], [5, 6, 10])

        r2 = self.client.post("/consultar", json={"hechos": ["BC", "BF", "BG"]})
        self.assertEqual(r2.status_code, 200)
        data2 = r2.json()
        self.assertEqual(data2["iniciales"], ["BC", "BF", "BG"])
        # Sin rastros de la primera consulta (R5/R6/R10, deducidas N/O/P/X).
        for regla in (5, 6, 10):
            self.assertNotIn(regla, data2["reglas_disparadas"])
            self.assertFalse(
                any(p["regla"] == regla for p in data2["traza"]),
                f"la traza de la 2da consulta contiene R{regla} de la 1ra",
            )
        for codigo in ("N", "O", "P", "X"):
            self.assertNotIn(codigo, data2["deducidas"])
        # La 2da consulta sí disparó su propia alerta.
        self.assertIn(27, data2["reglas_disparadas"])


class TestHistorialYFeedback(unittest.TestCase):
    """Endpoints del ciclo de refinamiento: historial, estadísticas y feedback.

    Cada test corre contra una base de historial temporal y vacía: se
    parcha motor_sbc.historial.DB_PATH porque la ruta queda ligada al
    importar el módulo y bajo `unittest discover` otro test pudo haberlo
    importado antes que la variable de entorno de este archivo.
    """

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

    def _consultar(self, hechos):
        r = self.client.post("/consultar", json={"hechos": hechos})
        self.assertEqual(r.status_code, 200)
        return r.json()

    # ------------------------------------------------------------------
    # GET /historial
    # ------------------------------------------------------------------
    def test_historial_vacio(self):
        r = self.client.get("/historial")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"consultas": []})

    def test_historial_registra_consulta(self):
        consulta = self._consultar(["M", "W"])
        r = self.client.get("/historial")
        self.assertEqual(r.status_code, 200)
        consultas = r.json()["consultas"]
        self.assertEqual(len(consultas), 1)
        entrada = consultas[0]
        # El id del historial coincide con el consulta_id de la respuesta.
        self.assertEqual(entrada["id"], consulta["consulta_id"])
        self.assertEqual(entrada["fuente"], "hechos")
        self.assertEqual(entrada["iniciales"], ["M", "W"])
        self.assertEqual(entrada["reglas"], [5, 6, 10])
        self.assertIsInstance(entrada["ts"], float)

    def test_historial_limite_y_orden(self):
        self._consultar(["M", "W"])
        self._consultar(["BC", "BF", "BG"])
        r = self.client.get("/historial", params={"limite": 1})
        self.assertEqual(r.status_code, 200)
        consultas = r.json()["consultas"]
        self.assertEqual(len(consultas), 1)
        # La más reciente primero.
        self.assertEqual(consultas[0]["iniciales"], ["BC", "BF", "BG"])

    def test_historial_limite_fuera_de_rango_422(self):
        self.assertEqual(
            self.client.get("/historial", params={"limite": 0}).status_code,
            422,
        )
        self.assertEqual(
            self.client.get("/historial", params={"limite": 101}).status_code,
            422,
        )

    # ------------------------------------------------------------------
    # POST /feedback
    # ------------------------------------------------------------------
    def test_feedback_registra_ok(self):
        r = self.client.post(
            "/feedback",
            json={
                "regla": 5,
                "aplicada": True,
                "funciono": True,
                "nota": "bajó el desperdicio",
            },
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json(), {"estado": "ok", "regla": 5})

    def test_feedback_regla_fuera_de_rango_422(self):
        for regla in (0, 31):
            r = self.client.post(
                "/feedback", json={"regla": regla, "aplicada": True}
            )
            self.assertEqual(r.status_code, 422, f"regla={regla}")

    def test_feedback_campos_opcionales(self):
        r = self.client.post(
            "/feedback", json={"regla": 10, "aplicada": False}
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["regla"], 10)

    # ------------------------------------------------------------------
    # GET /estadisticas
    # ------------------------------------------------------------------
    def test_estadisticas_vacio(self):
        r = self.client.get("/estadisticas")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["reglas"], {})
        self.assertEqual(data["total_consultas"], 0)

    def test_estadisticas_disparos_y_certeza(self):
        self._consultar(["M", "W"])   # dispara R5, R6 y R10
        r = self.client.post(
            "/feedback", json={"regla": 5, "aplicada": True, "funciono": True}
        )
        self.assertEqual(r.status_code, 201)

        data = self.client.get("/estadisticas").json()
        self.assertEqual(data["total_consultas"], 1)
        # Las claves de regla son strings aunque se numeran como enteros.
        self.assertTrue(all(isinstance(k, str) for k in data["reglas"]))
        for numero in ("5", "6", "10"):
            self.assertEqual(data["reglas"][numero]["disparos"], 1)
        r5 = data["reglas"]["5"]
        self.assertEqual(r5["aplicadas"], 1)
        self.assertEqual(r5["exitos"], 1)
        self.assertEqual(r5["fracasos"], 0)
        # Laplace: (éxitos + 1) / (conocidos + 2) = 2/3.
        self.assertAlmostEqual(r5["certeza"], 2 / 3)
        # Sin feedback con resultado conocido: certeza desconocida.
        self.assertIsNone(data["reglas"]["6"]["certeza"])

    def test_estadisticas_certeza_null_sin_resultado(self):
        r = self.client.post(
            "/feedback",
            json={"regla": 27, "aplicada": True, "funciono": None},
        )
        self.assertEqual(r.status_code, 201)
        data = self.client.get("/estadisticas").json()
        r27 = data["reglas"]["27"]
        self.assertEqual(r27["aplicadas"], 1)
        self.assertEqual(r27["exitos"], 0)
        self.assertIsNone(r27["certeza"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
