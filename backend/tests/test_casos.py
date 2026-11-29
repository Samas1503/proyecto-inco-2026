"""Pruebas reproducibles de los casos de uso del motor unificado."""

import contextlib
import io
import unittest

from motor_sbc.explicacion import ESTADO, reiniciar
from motor_sbc.marcos import HechoSimbolico, cargar_caso_1, cargar_caso_2, cargar_caso_3
from motor_sbc.motor_completo import MotorCompleto, REGLAS_AB_CARGADAS


def ejecutar_loader(loader):
    motor = MotorCompleto()
    reiniciar()
    with contextlib.redirect_stdout(io.StringIO()):
        motor.reset()
        for hecho in loader():
            motor.declare(hecho)
        motor.run(steps=500)
    return motor, list(ESTADO.traza)


def codigos_en_memoria(motor):
    codigos = []
    for fact_id in sorted(motor.facts):
        hecho = motor.facts[fact_id]
        codigo = hecho.get("codigo") if hasattr(hecho, "get") else None
        if codigo and codigo not in codigos:
            codigos.append(codigo)
    return codigos


class TestCasosFormales(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not REGLAS_AB_CARGADAS:
            raise unittest.SkipTest("reglas_modulos_a_b.py no está disponible")

    def test_caso1_clima_frio_y_familia(self):
        motor, traza = ejecutar_loader(cargar_caso_1)
        self.assertEqual([p["regla"] for p in traza], [5, 6, 10])
        memoria = codigos_en_memoria(motor)
        for codigo in ["N", "O", "P", "X"]:
            self.assertIn(codigo, memoria)

    def test_caso2_quincena_sol_y_grupos(self):
        motor, traza = ejecutar_loader(cargar_caso_2)
        self.assertEqual([p["regla"] for p in traza], [7, 8, 9])
        memoria = codigos_en_memoria(motor)
        for codigo in ["T", "U", "V"]:
            self.assertIn(codigo, memoria)

    def test_caso3_crisis_domingo_tarde(self):
        motor, traza = ejecutar_loader(cargar_caso_3)
        numeros = [p["regla"] for p in traza]
        self.assertEqual(numeros, [1, 27])
        self.assertNotIn(26, numeros)
        memoria = codigos_en_memoria(motor)
        for codigo in ["C", "D", "BH"]:
            self.assertIn(codigo, memoria)

    def test_cadena_conservacion_carne_no_queda_en_deadlock(self):
        motor = MotorCompleto()
        reiniciar()
        with contextlib.redirect_stdout(io.StringIO()):
            motor.reset()
            motor.declare(HechoSimbolico(codigo="AU", desc="Producto es Carne", valor=True))
            motor.run(steps=500)
        numeros = [p["regla"] for p in ESTADO.traza]
        self.assertEqual(numeros[:2], [22, 23])
        memoria = codigos_en_memoria(motor)
        for codigo in ["AV", "AW", "AX"]:
            self.assertIn(codigo, memoria)

    def test_cobertura_minima_de_las_30_reglas(self):
        escenarios = {
            1: ["A"], 2: ["E"], 3: ["E"], 4: ["I", "J"], 5: ["M"], 6: ["M"],
            7: ["Q", "R", "S"], 8: ["T"], 9: ["T"], 10: ["W"], 11: ["Y"],
            12: ["AA"], 13: ["AC"], 14: ["AE"], 15: ["AE"], 16: ["AH"],
            17: ["AJ"], 18: ["AL", "AM"], 19: ["AO"], 20: ["AQ"], 21: ["AS"],
            22: ["AU"], 23: ["AW"], 24: ["AY"], 25: ["BA"], 26: ["BC", "BD"],
            27: ["BC", "BF", "BG"], 28: ["BI"], 29: ["BK"], 30: ["BM"],
        }
        for regla, codigos in escenarios.items():
            with self.subTest(regla=regla):
                motor = MotorCompleto()
                reiniciar()
                with contextlib.redirect_stdout(io.StringIO()):
                    motor.reset()
                    for codigo in codigos:
                        motor.declare(HechoSimbolico(codigo=codigo, desc=codigo, valor=True))
                    motor.run(steps=500)
                self.assertIn(regla, [p["regla"] for p in ESTADO.traza])

    def test_no_hay_disparos_duplicados(self):
        for loader in (cargar_caso_1, cargar_caso_2, cargar_caso_3):
            with self.subTest(loader=loader.__name__):
                _, traza = ejecutar_loader(loader)
                numeros = [p["regla"] for p in traza]
                self.assertEqual(len(numeros), len(set(numeros)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
