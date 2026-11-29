"""
Preguntas del motor: metarazonamiento simple sobre la base de reglas.

Después de la inferencia, detecta reglas "casi disparadas": reglas AND
cuyas premisas están TODAS presentes en memoria salvo UNA, siempre que:

- la regla no se haya disparado ya (si se disparó, no hay nada que pedir);
- la premisa faltante sea una proposición de ENTRADA (algo que el usuario
  puede observar y afirmar: clima, clientes, stock...), no una proposición
  intermedia que el propio motor deduce en cadena;
- la regla no use conector OR en premisas (semántica distinta, fuera de
  alcance de esta heurística v1).

El resultado son preguntas accionables ("¿hay reservas de grupos
grandes?") que el frontend/CLI muestran para que la consulta pueda
profundizar en cadenas prometedoras en vez de quedarse muda.
"""

from .grafos import REGLAS_FORMAL
from .lenguaje import describir

# Proposiciones que alguna regla concluye: no son observables, las deduce
# el motor. Las de ENTRADA son las que solo aparecen como premisas.
_CONCLUIBLES = {c for r in REGLAS_FORMAL.values() for c in r["conclusiones"]}


def proposiciones_de_entrada():
    """Códigos que aparecen como premisa y nunca como conclusión."""
    premisas = {p for r in REGLAS_FORMAL.values() for p in r["premisas"]}
    return sorted(premisas - _CONCLUIBLES)


def sugerir_preguntas(memoria, reglas_disparadas):
    """Detecta cadenas casi completas y devuelve preguntas sugeridas.

    memoria: códigos presentes tras la inferencia (iniciales + deducidas).
    reglas_disparadas: números de regla ya disparados.

    Devuelve [{"regla", "faltante", "descripcion_faltante",
               "presentes", "pregunta"}] ordenado por número de regla.
    """
    presentes = set(memoria)
    disparadas = set(reglas_disparadas)
    sugeridas = []
    for numero in sorted(REGLAS_FORMAL):
        info = REGLAS_FORMAL[numero]
        if numero in disparadas or info["conector"] != "and":
            continue
        premisas = info["premisas"]
        if len(premisas) < 2:
            continue   # reglas de premisa única: no hay progreso parcial real
        faltantes = [p for p in premisas if p not in presentes]
        if len(faltantes) != 1:
            continue
        if not any(p in presentes for p in premisas):
            continue   # exige progreso parcial genuino: al menos una premisa presente
        faltante = faltantes[0]
        if faltante in _CONCLUIBLES:
            continue   # la deduce otra regla: no es algo que el usuario responda
        sugeridas.append({
            "regla": numero,
            "faltante": faltante,
            "descripcion_faltante": describir(faltante),
            "presentes": [p for p in premisas if p in presentes],
            "pregunta": f"¿{describir(faltante)}?",
        })
    return sugeridas
