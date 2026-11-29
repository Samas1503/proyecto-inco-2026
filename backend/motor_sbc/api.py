"""
API REST del paquete motor_sbc — SBC de inventarios gastronómicos.

Expone el motor de inferencia (Experta, clase MotorCompleto) por HTTP para
consumirlo desde el frontend o cualquier cliente. Es un canal más sobre la
fachada AgenteSBC: los endpoints devuelven el mismo resultado estructurado
que devuelve AgenteSBC.consultar().

Uso:

    pip install 'motor-sbc[api]'        # o: pip install fastapi uvicorn
    uvicorn motor_sbc.api:app --port 8000

o directamente:

    python -m motor_sbc.api             # uvicorn embebido en :8000

Documentación interactiva (Swagger/ReDoc) en /docs y /redoc.

Concurrencia
------------
El motor registra la traza de cada consulta en un estado GLOBAL de proceso
(motor_sbc.explicacion.ESTADO), compartido por todos los agentes. Si dos
requests consultaran en paralelo, las trazas y los grafos se entremezclarían.
Por eso toda la secuencia «crear agente -> cargar hechos -> consultar» se
ejecuta bajo el lock global _CONSULTA_LOCK: las consultas se serializan, lo
cual es aceptable para un prototipo académico y garantiza resultados
consistentes por request.
"""

import threading
from typing import Any, Callable, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import __version__
from .agente import AgenteSBC, CASOS
from .explicacion import CATALOGO
from .grafos import REGLAS_FORMAL

# Serializa las consultas: la traza vive en estado global de proceso
# (explicacion.ESTADO); ver docstring del módulo.
_CONSULTA_LOCK = threading.Lock()

# =====================================================================
# Modelos Pydantic (request/response)
# =====================================================================


class ConsultaRequest(BaseModel):
    """Cuerpo de POST /consultar.

    hechos: códigos formales ("M", "W", "BC") o aliases en lenguaje casi
    natural ("frio", "familia", "quiebre"). Los no reconocidos se informan
    en el resultado sin cortar la consulta.
    """

    hechos: Optional[List[str]] = Field(
        None, description="Proposiciones iniciales: códigos o aliases."
    )
    texto: Optional[str] = Field(
        None,
        description="Consulta en lenguaje natural (alternativa a 'hechos'). "
                    "El resultado incluye el parseo con lo reconocido.",
    )
    incluir_grafos: bool = Field(
        True,
        description="Incluir los grafos de inferencia y de decisiones.",
    )


class SaludResponse(BaseModel):
    """Estado del servicio."""

    estado: str = Field(..., examples=["ok"])
    motor: str = Field(..., examples=["MotorCompleto"])
    reglas: int = Field(..., examples=[30])
    version: str


class ReglaResponse(BaseModel):
    """Justificación estática de una regla de la base de conocimiento."""

    numero: int = Field(..., description="Número de regla (1..30).")
    premisa: str
    conclusion: str
    formal: str = Field(..., description="Forma lógica, p. ej. 'M → N'.")
    tipo: str = Field(..., description="'sugerencia' o 'alerta'.")
    deduce: List[str] = Field(..., description="Proposiciones que concluye.")


class ProposicionResponse(BaseModel):
    """Entrada del diccionario canónico de proposiciones (A..BN)."""

    desc: str
    categoria: str
    ranura: str
    valor: Any


class CasoResponse(BaseModel):
    """Metadata de un caso formal de uso."""

    numero: int
    titulo: str
    iniciales: List[str]
    esperadas: List[str]
    nota: Optional[str] = None


# =====================================================================
# Aplicación
# =====================================================================

app = FastAPI(
    title="motor-sbc",
    description=(
        "API REST del Sistema Basado en Conocimiento para optimización de "
        "inventarios gastronómicos (InCo 2026, FI-UNJu). Motor de inferencia "
        "Experta con 30 reglas (R1..R30) y 66 proposiciones (A..BN)."
    ),
    version=__version__,
)

# CORS permisivo: prototipo académico, el frontend puede estar en otro origen.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================================
# Helpers internos
# =====================================================================


def _ejecutar_consulta(
    cargar: Callable[[AgenteSBC], Any], incluir_grafos: bool = True
) -> Dict[str, Any]:
    """Ejecuta una consulta completa bajo el lock global.

    `cargar` recibe el agente recién creado y declara los hechos (por caso
    formal o por lista de códigos/aliases). Se serializa todo el ciclo
    crear -> cargar -> consultar porque la traza se acumula en estado
    global de proceso (ver docstring del módulo).
    """
    with _CONSULTA_LOCK:
        agente = AgenteSBC(incluir_grafos=incluir_grafos)
        cargar(agente)
        return agente.consultar()


def _regla_normalizada(numero: int) -> Optional[Dict[str, Any]]:
    """Justificación de la regla `numero` con campos completos, o None.

    El catálogo omite `tipo` en las reglas de sugerencia; acá se expone el
    valor por defecto explícito para que el esquema de respuesta sea estable.
    """
    entrada = CATALOGO.get(int(numero))
    if entrada is None:
        return None
    return {
        "numero": int(numero),
        "premisa": entrada.get("premisa", ""),
        "conclusion": entrada.get("conclusion", ""),
        "formal": entrada.get("formal", ""),
        "tipo": entrada.get("tipo", "sugerencia"),
        "deduce": list(entrada.get("deduce", ())),
    }


# =====================================================================
# Endpoints
# =====================================================================


@app.get("/salud", response_model=SaludResponse, tags=["estado"])
def salud() -> SaludResponse:
    """Estado del servicio: motor activo, cantidad de reglas y versión."""
    return SaludResponse(
        estado="ok",
        motor="MotorCompleto",
        reglas=len(REGLAS_FORMAL),
        version=__version__,
    )


@app.post("/consultar", tags=["inferencia"])
def consultar(pedido: ConsultaRequest) -> Dict[str, Any]:
    """Ejecuta el motor con hechos iniciales o texto en lenguaje natural.

    Acepta códigos formales ("M", "W") y aliases ("frio", "familia").
    Devuelve el resultado completo de AgenteSBC.consultar(): iniciales,
    no_reconocidos, memoria, deducidas, traza, reglas_disparadas, alertas,
    disparos, tope_alcanzado y (salvo incluir_grafos=false) los grafos.
    """
    texto = (pedido.texto or "").strip()
    hechos = [h for h in (pedido.hechos or []) if str(h).strip()]
    if bool(texto) == bool(hechos):
        raise HTTPException(
            status_code=422,
            detail=(
                "Indicá exactamente una fuente: 'texto' con una consulta en "
                "lenguaje natural (p. ej. 'hace frío y vienen familias') o "
                "'hechos' con códigos/aliases (p. ej. ['M', 'W'])."
            ),
        )
    if texto:
        return _ejecutar_consulta(
            lambda agente: agente.cargar_texto(texto),
            incluir_grafos=pedido.incluir_grafos,
        )
    return _ejecutar_consulta(
        lambda agente: agente.cargar_hechos(hechos),
        incluir_grafos=pedido.incluir_grafos,
    )


@app.post("/caso/{numero}", tags=["inferencia"])
def consultar_caso(numero: int) -> Dict[str, Any]:
    """Ejecuta uno de los tres casos formales (1, 2 o 3) y devuelve el resultado."""
    if numero not in CASOS:
        raise HTTPException(
            status_code=404,
            detail=f"Caso {numero} inexistente. Casos válidos: {sorted(CASOS)}.",
        )
    return _ejecutar_consulta(lambda agente: agente.cargar_caso(numero))


@app.get("/reglas", response_model=List[ReglaResponse], tags=["conocimiento"])
def listar_reglas() -> List[Dict[str, Any]]:
    """Catálogo completo de las 30 reglas con su justificación estática."""
    return [
        regla
        for numero in sorted(CATALOGO)
        if (regla := _regla_normalizada(numero)) is not None
    ]


@app.get("/reglas/{numero}", response_model=ReglaResponse, tags=["conocimiento"])
def obtener_regla(numero: int) -> Dict[str, Any]:
    """Justificación estática de una regla puntual (R1..R30)."""
    regla = _regla_normalizada(numero)
    if regla is None:
        raise HTTPException(
            status_code=404,
            detail=f"Regla R{numero} inexistente. El catálogo cubre R1..R30.",
        )
    return regla


@app.get(
    "/proposiciones",
    response_model=Dict[str, ProposicionResponse],
    tags=["conocimiento"],
)
def proposiciones() -> Dict[str, Any]:
    """Diccionario canónico código -> {desc, categoria, ranura, valor}."""
    return AgenteSBC.proposiciones()


@app.get("/casos", response_model=List[CasoResponse], tags=["conocimiento"])
def casos() -> List[CasoResponse]:
    """Metadata de los tres casos formales (titulo, iniciales, esperadas)."""
    return [
        CasoResponse(
            numero=numero,
            titulo=caso["titulo"],
            iniciales=caso["iniciales"],
            esperadas=caso["esperadas"],
            nota=caso.get("nota"),
        )
        for numero, caso in sorted(CASOS.items())
    ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("motor_sbc.api:app", host="0.0.0.0", port=8000)
