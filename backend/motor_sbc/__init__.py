"""motor_sbc — Sistema Basado en Conocimiento para inventarios gastronómicos.

API pública del paquete. Uso típico:

    from motor_sbc import AgenteSBC
    agente = AgenteSBC()
    agente.cargar_caso(1)
    resultado = agente.consultar()
"""

from .marcos import (
    DICCIONARIO_PROPOSICIONES,
    HechoSimbolico,
    MarcoCliente,
    MarcoContexto,
    MarcoInsumo,
    MarcoOperacion,
    MarcoProveedor,
    cargar_caso_1,
    cargar_caso_2,
    cargar_caso_3,
)
from .motor_completo import MotorCompleto, REGLAS_AB_CARGADAS
from .agente import AgenteSBC

__all__ = [
    "AgenteSBC",
    "MotorCompleto",
    "REGLAS_AB_CARGADAS",
    "DICCIONARIO_PROPOSICIONES",
    "HechoSimbolico",
    "MarcoContexto",
    "MarcoCliente",
    "MarcoInsumo",
    "MarcoProveedor",
    "MarcoOperacion",
    "cargar_caso_1",
    "cargar_caso_2",
    "cargar_caso_3",
]

__version__ = "1.0.0"
