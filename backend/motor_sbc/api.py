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
from typing import Any, Callable, Dict, List, Optional, Union

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import __version__, historial
from .agente import AgenteSBC, CASOS
from .analisis import analizar_regla, _normalizar_codigos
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


class ConsultaRegistradaResponse(BaseModel):
    """Resumen persistido de una consulta del historial."""

    id: int = Field(..., description="Id asignado al registrar la consulta.")
    ts: float = Field(..., description="Timestamp unix del registro.")
    fuente: Optional[str] = Field(
        None, description="Origen de los hechos: 'texto', 'hechos', etc."
    )
    texto: Optional[str] = Field(
        None, description="Consulta original si la fuente fue texto."
    )
    iniciales: List[str] = Field(
        ..., description="Proposiciones declaradas al iniciar la consulta."
    )
    reglas: List[Union[int, str]] = Field(
        ...,
        description="Reglas disparadas durante la consulta: enteros "
                    "(R1..R30) o strings 'C<id>' para reglas custom.",
    )


class HistorialResponse(BaseModel):
    """Consultas recientes, de la más nueva a la más vieja."""

    consultas: List[ConsultaRegistradaResponse]


class EstadisticaReglaResponse(BaseModel):
    """Uso y éxito empírico de una regla (cruce consultas × feedback)."""

    disparos: int = Field(
        ..., description="Veces que la regla se disparó en consultas."
    )
    aplicadas: int = Field(
        ..., description="Veces que el usuario aplicó su recomendación."
    )
    exitos: int = Field(..., description="Aplicaciones con buen resultado.")
    fracasos: int = Field(..., description="Aplicaciones con mal resultado.")
    certeza: Optional[float] = Field(
        None,
        description="Certeza empírica con suavizado de Laplace, "
                    "(éxitos+1)/(conocidos+2); null si ninguna aplicación "
                    "tiene resultado conocido.",
    )


class EstadisticasResponse(BaseModel):
    """Estadísticas por regla y volumen total del historial."""

    reglas: Dict[str, EstadisticaReglaResponse] = Field(
        ...,
        description="Estadística por regla; claves '1'..'30' en string "
                    "(JSON no admite claves numéricas).",
    )
    total_consultas: int = Field(
        ..., description="Cantidad total de consultas registradas."
    )


class FeedbackRequest(BaseModel):
    """Cuerpo de POST /feedback: resultado real de una recomendación.

    aplicada indica si el usuario siguió la recomendación de la regla;
    funciono registra el resultado cuando ya se conoce (null si aún no).
    """

    regla: int = Field(..., ge=1, le=30, description="Número de regla (1..30).")
    aplicada: bool = Field(
        ..., description="El usuario aplicó la recomendación de la regla."
    )
    funciono: Optional[bool] = Field(
        None,
        description="Resultado conocido: true si funcionó, false si no, "
                    "null si todavía no se sabe.",
    )
    nota: str = Field("", description="Nota libre del usuario.")
    consulta_id: Optional[int] = Field(
        None,
        description="Id de la consulta que disparó la recomendación "
                    "(del historial), si aplica.",
    )


class FeedbackResponse(BaseModel):
    """Confirmación del registro de feedback."""

    estado: str = Field(..., examples=["ok"])
    regla: int = Field(
        ..., description="Regla a la que quedó asociado el feedback."
    )


class ReglaCustomRequest(BaseModel):
    """Cuerpo de POST /reglas/validar y POST /reglas.

    Una regla custom es un AND positivo de códigos del diccionario:
    dispara cuando TODOS sus antecedentes están en memoria y agrega sus
    consecuentes (post-cadena sobre el resultado del motor experta).
    """

    antecedentes: List[str] = Field(
        ...,
        description="Códigos premisa (AND): la regla dispara si todos "
                    "están en memoria.",
    )
    consecuentes: List[str] = Field(
        ...,
        description="Códigos conclusión: se agregan a la memoria al "
                    "disparar la regla.",
    )
    descripcion: str = Field(
        "",
        description="Justificación legible por humanos (opcional).",
    )
    salience: int = Field(
        0,
        description="Prioridad relativa entre reglas custom en la "
                    "post-cadena (mayor primero).",
    )


class ReglaCustomResponse(BaseModel):
    """Una regla custom persistida (GET /reglas/custom)."""

    id: int
    antecedentes: List[str]
    consecuentes: List[str]
    descripcion: str
    salience: int
    ts: float
    activa: bool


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


@app.post("/reglas/validar", tags=["reglas-custom"])
def validar_regla_custom(pedido: ReglaCustomRequest) -> Dict[str, Any]:
    """Analiza una regla candidata contra la base formal (sin persistirla).

    Devuelve el dict completo de `analisis.analizar_regla`: errores,
    contradicciones, solapamientos, impacto{veredicto, resumen,
    escenarios_simulados, decisiones_antes, decisiones_despues,
    conflictos_antes, conflictos_despues, escenarios_nuevos_con_decision,
    habilita_reglas, nunca_dispara, razones} y el flag `valida`.
    """
    return analizar_regla(
        pedido.antecedentes, pedido.consecuentes, pedido.salience)


@app.get("/reglas/custom", tags=["reglas-custom"])
def listar_reglas_custom() -> Dict[str, Any]:
    """Todas las reglas custom persistidas (activas e inactivas)."""
    return {"reglas": historial.listar_reglas_custom()}


@app.post("/reglas", status_code=201, tags=["reglas-custom"])
def crear_regla_custom(pedido: ReglaCustomRequest) -> Dict[str, Any]:
    """Valida y persiste una regla custom.

    Corre primero el mismo análisis que POST /reglas/validar: si hay
    errores duros responde 422 con la lista en `detail`; si no, guarda la
    regla activa y devuelve 201 {"id", "validacion"}.
    """
    validacion = analizar_regla(
        pedido.antecedentes, pedido.consecuentes, pedido.salience)
    if not validacion["valida"]:
        raise HTTPException(status_code=422, detail=validacion["errores"])
    # Se persiste la forma normalizada (códigos canónicos en mayúsculas,
    # sin duplicados) que validó el análisis — igual criterio que el motor.
    regla_id = historial.crear_regla_custom(
        _normalizar_codigos(pedido.antecedentes),
        _normalizar_codigos(pedido.consecuentes),
        pedido.descripcion, pedido.salience)
    return {"id": regla_id, "validacion": validacion}


@app.delete("/reglas/custom/{regla_id}", tags=["reglas-custom"])
def borrar_regla_custom(regla_id: int) -> Dict[str, Any]:
    """Desactiva una regla custom (borrado lógico). 404 si no existe."""
    if not historial.desactivar_regla_custom(regla_id):
        raise HTTPException(
            status_code=404,
            detail=f"Regla custom C{regla_id} inexistente o ya inactiva.")
    return {"estado": "ok"}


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


@app.get("/historial", response_model=HistorialResponse, tags=["historial"])
def historial_reciente(
    limite: int = Query(
        20,
        ge=1,
        le=100,
        description="Máximo de consultas a devolver (default 20, tope 100).",
    ),
) -> Dict[str, Any]:
    """Las consultas más recientes registradas por el motor.

    Ordenadas de la más nueva a la más vieja: id, timestamp unix, fuente,
    texto original, proposiciones iniciales y reglas disparadas. Alimenta
    la vista de historial del dashboard.
    """
    return {"consultas": historial.ultimas_consultas(limite)}


@app.get(
    "/estadisticas",
    response_model=EstadisticasResponse,
    tags=["historial"],
)
def estadisticas() -> Dict[str, Any]:
    """Uso y éxito por regla, más el total de consultas registradas.

    Las claves de `reglas` son strings ("1".."30") aunque internamente se
    numeran como enteros: JSON no admite claves numéricas y el frontend
    las consume como strings. `certeza` es la certeza empírica de la regla
    (suavizado de Laplace) o null si ninguna aplicación tiene resultado
    conocido.
    """
    stats = historial.estadisticas_reglas()
    # El contrato del dashboard exige total_consultas y historial.py no
    # expone un contador: se cuenta directo sobre la misma base (sqlite o
    # postgres, según lo que resuelva _conectar).
    with historial._conectar() as con:
        total = con.execute("SELECT COUNT(*) FROM consultas").fetchone()[0]
    return {
        "reglas": {str(numero): s for numero, s in stats.items()},
        "total_consultas": int(total),
    }


@app.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=201,
    tags=["historial"],
)
def enviar_feedback(pedido: FeedbackRequest) -> FeedbackResponse:
    """Registra el resultado real de aplicar la recomendación de una regla.

    `regla` debe estar en 1..30 (422 en caso contrario). `funciono` puede
    ser null si el resultado todavía no se conoce; `consulta_id` vincula el
    feedback con la consulta del historial que disparó la recomendación.
    """
    historial.registrar_feedback(
        pedido.regla,
        pedido.aplicada,
        pedido.funciono,
        pedido.nota,
        pedido.consulta_id,
    )
    return FeedbackResponse(estado="ok", regla=pedido.regla)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("motor_sbc.api:app", host="0.0.0.0", port=8000)
