"""Tests de la CLI one-shot (motor_sbc.cli) y del REPL (motor_sbc.repl)."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Dependencias vendorizadas del entorno del proyecto (experta); se agregan
# al PYTHONPATH del subproceso solo si existen, sin romper otros entornos.
DEPS_DIR = Path("/tmp/proyecto-inco-deps")


def _entorno():
    env = dict(os.environ)
    candidatos = [str(BACKEND_DIR)]
    if DEPS_DIR.is_dir():
        candidatos.append(str(DEPS_DIR))
    actual = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(candidatos + ([actual] if actual else []))
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def correr_cli(*args, entrada=None):
    """Ejecuta `python -m motor_sbc.cli ...` en un subproceso."""
    return subprocess.run(
        [sys.executable, "-m", "motor_sbc.cli", *[str(a) for a in args]],
        input=entrada,
        capture_output=True, text=True, encoding="utf-8",
        env=_entorno(), timeout=120,
    )


class TestCLIUnoSoloTiro(unittest.TestCase):
    def test_caso1_menciona_r5_y_deduce_x(self):
        p = correr_cli("--caso", "1")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("R5", p.stdout)
        self.assertIn("menú caliente", p.stdout)
        self.assertIn("(X)", p.stdout)

    def test_hechos_json_deduce_bh_y_dispara_r27(self):
        p = correr_cli("--hechos", "BC,BF,BG", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertIn("BH", data["deducidas"])
        self.assertIn(27, data["reglas_disparadas"])

    def test_json_puro_sin_ruido_previo(self):
        p = correr_cli("--hechos", "frio familia", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)   # json.loads directo del stdout
        self.assertIn("N", data["deducidas"])
        self.assertIn("X", data["deducidas"])

    def test_paso_a_paso_muestra_ciclo_1(self):
        p = correr_cli("--caso", "1", "--paso-a-paso")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Ciclo 1", p.stdout)
        self.assertIn("regla R5", p.stdout)

    def test_grafo_genera_dot_no_vacio(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "inferencia.dot")
            p = correr_cli("--caso", "1", "--grafo", ruta)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue(os.path.isfile(ruta))
            self.assertGreater(os.path.getsize(ruta), 0)
            with open(ruta, encoding="utf-8") as f:
                self.assertIn("digraph", f.read())
            # el grafo de decisiones se genera al lado, con sufijo .decisiones
            decisiones = os.path.join(tmp, "inferencia.decisiones.dot")
            self.assertTrue(os.path.isfile(decisiones))
            self.assertGreater(os.path.getsize(decisiones), 0)

    def test_error_de_uso_devuelve_2(self):
        p = correr_cli("--caso", "99")
        self.assertEqual(p.returncode, 2)


class TestREPL(unittest.TestCase):
    def _repl_en_proceso(self, lineas):
        """Corre el REPL alimentándolo con un StringIO como stdin."""
        from motor_sbc.repl import bucle_repl
        stdin_viejo = sys.stdin
        sys.stdin = io.StringIO(lineas)
        salida = io.StringIO()
        try:
            with redirect_stdout(salida):
                bucle_repl()
        finally:
            sys.stdin = stdin_viejo
        return salida.getvalue()

    def test_repl_pipeado_caso1_consultar_salir(self):
        p = correr_cli(entrada="caso 1\nconsultar\nsalir\n")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Sugerencia", p.stdout)
        self.assertIn("menú caliente", p.stdout)
        self.assertIn("R5", p.stdout)

    def test_repl_en_proceso_memoria_y_porque(self):
        salida = self._repl_en_proceso(
            "caso 1\nconsultar\nmemoria\nporque R5\nsalir\n")
        self.assertIn("Sugerencia", salida)
        self.assertIn("Temperatura es frío", salida)   # memoria describe M
        self.assertIn("M → N", salida)                 # porque R5: forma lógica

    def test_repl_paso_replay_hasta_el_fin(self):
        salida = self._repl_en_proceso(
            "caso 1\npaso\npaso\npaso\npaso\nsalir\n")
        self.assertIn("Ciclo 1", salida)
        self.assertIn("Ciclo 3", salida)
        self.assertIn("fin de la inferencia", salida)

    def test_repl_hechos_acumulativos_y_eof(self):
        # sin 'salir': EOF (Ctrl+D) también cierra el REPL limpio
        salida = self._repl_en_proceso("hechos M\nhechos W\nconsultar\n")
        self.assertIn("Cargadas: M", salida)
        self.assertIn("menú al plato (X)", salida)


if __name__ == "__main__":
    unittest.main(verbosity=2)
