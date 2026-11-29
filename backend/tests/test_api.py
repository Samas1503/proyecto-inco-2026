"""Tests de la API REST (motor_sbc.api) con fastapi.testclient.TestClient."""

import unittest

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
