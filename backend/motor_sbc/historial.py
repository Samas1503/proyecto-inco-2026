"""
Historial de consultas y feedback: la memoria empírica del SBC.

Persiste cada consulta del motor y el feedback posterior del usuario
(¿aplicó la recomendación? ¿funcionó?), y calcula estadísticas por regla
que alimentan la certeza empírica de las decisiones. Es el componente
central del ciclo de refinamiento de la base de conocimiento: el sistema
no aprende reglas solo, pero acumula la evidencia con la que el experto
humano las refina (ver docs/08 y la sección de certeza empírica).

Diseño:
- SQLite estándar (stdlib), base en datos/historial.db del proyecto.
  HISTORIAL_PATH permite redirigirla (tests usan :memory: vía tmp).
- Certeza con suavizado de Laplace: (éxitos + 1) / (aplicadas + 2).
  Con pocas observaciones la certeza queda cerca de 0.5 (prior honesto);
  converge a la tasa real a medida que crece la evidencia.
- registrar_consulta es idempotente por sesión: el agente la invoca una
  sola vez por consultar().
"""

import json
import os
import sqlite3
import time
from pathlib import Path

_DIR_DATOS = Path(__file__).resolve().parents[1] / "datos"
DB_PATH = Path(os.environ.get("SBC_HISTORIAL_DB", _DIR_DATOS / "historial.db"))

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS consultas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    fuente TEXT,
    texto TEXT,
    iniciales TEXT NOT NULL,     -- JSON list
    reglas TEXT NOT NULL,        -- JSON list de números
    deducidas TEXT NOT NULL,     -- JSON list
    traza TEXT NOT NULL          -- JSON completa
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    consulta_id INTEGER,
    regla INTEGER NOT NULL,
    aplicada INTEGER NOT NULL,   -- 1/0: el usuario aplicó la recomendación
    funciono INTEGER,            -- 1/0/NULL: resultado conocido o no
    nota TEXT,
    ts REAL NOT NULL,
    FOREIGN KEY (consulta_id) REFERENCES consultas(id)
);
CREATE TABLE IF NOT EXISTS reglas_custom (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    antecedentes TEXT NOT NULL,  -- JSON list de códigos (AND positivo)
    consecuentes TEXT NOT NULL,  -- JSON list de códigos
    descripcion TEXT,
    salience INTEGER NOT NULL DEFAULT 0,
    ts REAL NOT NULL,
    activa INTEGER NOT NULL DEFAULT 1   -- borrado lógico: 0 = desactivada
);
"""


def _url_postgres():
    """URL de Postgres (Neon) si está configurada, o None."""
    return os.environ.get("SBC_DATABASE_URL") or os.environ.get("DATABASE_URL")


def _conectar(db_path=None):
    """Conexión a la base del historial.

    Por defecto SQLite local. Si existe SBC_DATABASE_URL/DATABASE_URL con
    una URL postgres:// (o postgresql://) — el caso de Neon en producción —
    usa psycopg (dependencia opcional, extra [deploy]) con el esquema
    adaptado. Los tests y el desarrollo local siguen en SQLite.
    """
    url = _url_postgres()
    if url and str(url).startswith(("postgres://", "postgresql://")) and db_path is None:
        import psycopg  # dependencia opcional: pip install 'psycopg[binary]'
        con = psycopg.connect(url)
        esquema_pg = _ESQUEMA.replace("INTEGER PRIMARY KEY AUTOINCREMENT",
                                      "INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY")
        with con.cursor() as cur:
            cur.execute(esquema_pg)
        con.commit()
        return con
    ruta = db_path or DB_PATH
    if str(ruta) != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(ruta))
    con.executescript(_ESQUEMA)
    return con


def _es_postgres(con):
    return type(con).__module__.startswith("psycopg")


def _marcadores(con, n):
    """Placeholders según el driver: ? para sqlite, %s para psycopg."""
    return ",".join(["%s"] * n) if _es_postgres(con) else ",".join(["?"] * n)


def registrar_consulta(resultado, fuente="", texto="", db_path=None):
    """Persiste una consulta ejecutada. Devuelve el id asignado."""
    with _conectar(db_path) as con:
        cur = con.execute(
            "INSERT INTO consultas (ts, fuente, texto, iniciales, reglas, deducidas, traza)"
            f" VALUES ({_marcadores(con, 7)})"
            + (" RETURNING id" if _es_postgres(con) else ""),
            (time.time(), fuente, texto,
             json.dumps(resultado.get("iniciales", []), ensure_ascii=False),
             json.dumps(resultado.get("reglas_disparadas", [])),
             json.dumps(resultado.get("deducidas", [])),
             json.dumps(resultado.get("traza", []), ensure_ascii=False)))
        if _es_postgres(con):
            fila = cur.fetchone()
            return fila[0] if fila else None
        return cur.lastrowid


def registrar_feedback(regla, aplicada, funciono=None, nota="", consulta_id=None, db_path=None):
    """Registra el resultado real de una recomendación.

    aplicada: bool — el usuario siguió la recomendación de la regla.
    funciono: bool o None — si se sabe, el resultado fue bueno o no.
    """
    with _conectar(db_path) as con:
        con.execute(
            "INSERT INTO feedback (consulta_id, regla, aplicada, funciono, nota, ts)"
            f" VALUES ({_marcadores(con, 6)})",
            (consulta_id, int(regla), int(bool(aplicada)),
             None if funciono is None else int(bool(funciono)), nota, time.time()))


def _clave_regla(valor):
    """Normaliza una referencia de regla leída del historial.

    Las reglas del motor base son enteros (1..30); las reglas custom se
    guardan en la traza como strings "C<id>". Las claves numéricas en
    string ("5") se normalizan a int para no duplicar entradas.
    """
    try:
        return int(valor)
    except (TypeError, ValueError):
        return str(valor)


def estadisticas_reglas(db_path=None):
    """Uso y éxito por regla, cruzando consultas y feedback.

    Devuelve {numero: {"disparos", "aplicadas", "exitos", "fracasos",
    "certeza"}} incluyendo reglas con feedback aunque hoy no tengan
    disparos recientes. certeza usa suavizado de Laplace y es None si la
    regla jamás fue aplicada con resultado conocido. Las claves pueden
    ser enteros (reglas base) o strings "C<id>" (reglas custom).
    """
    with _conectar(db_path) as con:
        stats = {}
        for (reglas_json,) in con.execute("SELECT reglas FROM consultas"):
            for numero in json.loads(reglas_json):
                clave = _clave_regla(numero)
                stats.setdefault(clave, {"disparos": 0, "aplicadas": 0,
                                         "exitos": 0, "fracasos": 0})
                stats[clave]["disparos"] += 1
        for regla, aplicada, funciono in con.execute(
                "SELECT regla, aplicada, funciono FROM feedback"):
            regla = int(regla)
            stats.setdefault(regla, {"disparos": 0, "aplicadas": 0,
                                     "exitos": 0, "fracasos": 0})
            if aplicada:
                stats[regla]["aplicadas"] += 1
                if funciono == 1:
                    stats[regla]["exitos"] += 1
                elif funciono == 0:
                    stats[regla]["fracasos"] += 1
    for numero, s in stats.items():
        conocidos = s["exitos"] + s["fracasos"]
        s["certeza"] = ((s["exitos"] + 1) / (conocidos + 2)) if conocidos else None
    return stats


def ultimas_consultas(limite=20, db_path=None):
    """Las consultas más recientes, de la más nueva a la más vieja."""
    with _conectar(db_path) as con:
        filas = con.execute(
            "SELECT id, ts, fuente, texto, iniciales, reglas FROM consultas"
            f" ORDER BY id DESC LIMIT {_marcadores(con, 1)}", (limite,)).fetchall()
    return [{"id": f[0], "ts": f[1], "fuente": f[2], "texto": f[3],
             "iniciales": json.loads(f[4]), "reglas": json.loads(f[5])}
            for f in filas]


# =====================================================================
# Reglas custom: la capa editable de la base de conocimiento
# =====================================================================

def crear_regla_custom(antecedentes, consecuentes, descripcion="",
                       salience=0, db_path=None):
    """Persiste una regla custom y devuelve el id asignado.

    La regla se guarda como AND positivo de códigos del diccionario:
    dispara cuando TODOS sus antecedentes están en memoria y agrega los
    consecuentes (post-cadena, ver agente._encadenar_reglas_custom).
    """
    with _conectar(db_path) as con:
        cur = con.execute(
            "INSERT INTO reglas_custom"
            " (antecedentes, consecuentes, descripcion, salience, ts, activa)"
            f" VALUES ({_marcadores(con, 6)})"
            + (" RETURNING id" if _es_postgres(con) else ""),
            (json.dumps(list(antecedentes), ensure_ascii=False),
             json.dumps(list(consecuentes), ensure_ascii=False),
             descripcion or "", int(salience), time.time(), 1))
        if _es_postgres(con):
            fila = cur.fetchone()
            return fila[0] if fila else None
        return cur.lastrowid


def _fila_regla_custom(fila):
    return {
        "id": fila[0],
        "antecedentes": json.loads(fila[1]),
        "consecuentes": json.loads(fila[2]),
        "descripcion": fila[3] or "",
        "salience": int(fila[4]),
        "ts": float(fila[5]),
        "activa": bool(fila[6]),
    }


def listar_reglas_custom(solo_activas=False, db_path=None):
    """Devuelve las reglas custom ordenadas por id.

    solo_activas=True filtra las desactivadas (borrado lógico): es el
    conjunto que el agente ejecuta en la post-cadena de cada consulta.
    Por defecto lista todas (el editor muestra también las inactivas).
    """
    with _conectar(db_path) as con:
        consulta = ("SELECT id, antecedentes, consecuentes, descripcion,"
                    " salience, ts, activa FROM reglas_custom"
                    + (" WHERE activa = 1" if solo_activas else "")
                    + " ORDER BY id")
        return [_fila_regla_custom(f) for f in con.execute(consulta)]


def desactivar_regla_custom(regla_id, db_path=None):
    """Desactiva una regla custom (borrado lógico). Devuelve True si existía.

    Se opta por borrado lógico y no físico: las consultas históricas que
    ya registraron "C<id>" en su traza conservan así la fila que explica
    de qué regla se trataba (trazabilidad de la memoria empírica).
    """
    with _conectar(db_path) as con:
        cur = con.execute(
            "UPDATE reglas_custom SET activa = 0 WHERE id = "
            f"{_marcadores(con, 1)} AND activa = 1", (regla_id,))
        return cur.rowcount > 0
