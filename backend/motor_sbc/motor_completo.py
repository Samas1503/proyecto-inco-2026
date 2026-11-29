"""
Motor de Inferencia Unificado
Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026)
Punto 5: Desarrollador de Interfaz y Módulo de Explicación

Une en un solo motor las reglas de todos los puntos:

  - Módulos A y B (Punto 3, reglas R_A a R_R)  -> archivo `reglas_modulos_a_b.py`
  - Módulos C, D y E (Punto 4, R_S a R_AD)     -> `reglas_modulos_c_d_e.py`

Mientras el archivo del Punto 3 no exista, se usan como reemplazo las reglas de
demostración de `marcos.py` (R5, R6 y R10), y `REGLAS_AB_CARGADAS` queda en False.

Cómo integrar el Punto 3
------------------------
Copiar su archivo a esta carpeta con el nombre `reglas_modulos_a_b.py`. Se
detectan solas todas las clases que hereden de KnowledgeEngine definidas en ese
archivo. Si el archivo tiene otro nombre, cambiar NOMBRE_MODULO_AB.
(Si tiene las reglas de demostración repetidas, no importa: el motor de
demostración deja de usarse apenas se encuentra el archivo real.)
"""

import importlib
import inspect

from .marcos import KnowledgeEngine, MotorDemostracionCaso1
from .reglas_modulos_c_d_e import MotorModulosCDE
from .explicacion import instrumentar

NOMBRE_MODULO_AB = "motor_sbc.reglas_modulos_a_b"


def _clases_reglas_ab():
    """Devuelve las clases de motor del Punto 3, o [] si el archivo no existe."""
    try:
        modulo = importlib.import_module(NOMBRE_MODULO_AB)
    except ModuleNotFoundError as error:
        if error.name == NOMBRE_MODULO_AB:   # el archivo no está: caso normal
            return []
        raise                                 # falta otra dependencia: avisar
    return [
        c for _, c in inspect.getmembers(modulo, inspect.isclass)
        if issubclass(c, KnowledgeEngine) and c is not KnowledgeEngine
        and c.__module__ == modulo.__name__
    ]


_CLASES_AB = _clases_reglas_ab()
REGLAS_AB_CARGADAS = bool(_CLASES_AB)
_BASES = (MotorModulosCDE,) + tuple(_CLASES_AB or [MotorDemostracionCaso1])


class MotorCompleto(*_BASES):
    """Motor con todas las reglas disponibles y explicación de cada disparo."""


instrumentar(MotorCompleto)
