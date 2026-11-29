"""
Frontend Streamlit del Sistema Basado en Conocimiento (SBC) para inventarios gastronómicos.

Consume el paquete ``motor_sbc`` (backend/motor_sbc): la fachada ``AgenteSBC``
centraliza la carga de hechos/marcos, la ejecución del motor Experta y el
empaquetado del resultado — traza estructurada, proposiciones deducidas y los
grafos de inferencia/decisión que acá se visualizan con replay paso a paso
(Graphviz) o de forma interactiva (streamlit-agraph).
"""

import json
import sys
from pathlib import Path

import streamlit as st

try:
    import motor_sbc  # noqa: F401
except ImportError:
    # Fallback defensivo para ejecutar la app sin instalar el paquete.
    # La forma correcta es `pip install -e ./backend` (requirements.txt raíz).
    BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

from motor_sbc import AgenteSBC, REGLAS_AB_CARGADAS  # noqa: E402
from motor_sbc.carga_interactiva import con_simbolicos  # noqa: E402
from motor_sbc.grafos import a_dot  # noqa: E402
from motor_sbc.historial import estadisticas_reglas, registrar_feedback, ultimas_consultas  # noqa: E402
from motor_sbc.marcos import (  # noqa: E402
    DICCIONARIO_PROPOSICIONES,
    MarcoCliente,
    MarcoContexto,
    MarcoInsumo,
    MarcoOperacion,
    MarcoProveedor,
)

# streamlit-agraph es opcional: sin él se usa solo el render estático Graphviz.
try:
    from streamlit_agraph import Config, Edge, Node, agraph
    AGRAPH_DISPONIBLE = True
except ImportError:
    AGRAPH_DISPONIBLE = False


# Metadata de los casos formales (titulo, iniciales, esperadas, nota).
CASOS = AgenteSBC.casos_disponibles()

# Paleta "node-editor oscuro" para los grafos (interactivo y estático).
# El color va en el BORDE de las tarjetas; el relleno es oscuro en todos.
COLORES_TIPO = {
    "inicial": "#2DD4BF",   # teal
    "deducida": "#60A5FA",  # azul
    "accion": "#FBBF24",    # dorado
    "regla": "#A78BFA",     # violeta
}
COLOR_ALERTA = "#F43F5E"    # rosa/rojo (reglas R27/R28 y nodos marcados como alerta)
COLOR_NODO_FONDO = "#1E1B33"    # relleno de las tarjetas de nodo
COLOR_NODO_FONDO_HOVER = "#2A2450"
COLOR_TEXTO_NODO = "#EDEBFF"
COLOR_ARISTA = "#4E7DD0"        # azul brillante de las aristas
COLOR_ARISTA_HOVER = "#A78BFA"  # violeta al pasar el mouse / seleccionar

# Hoja de estilo de la app: oscuro violeta "premium" tipo SaaS de IA.
# Selectores apuntados a los data-testid estables de Streamlit 1.x.
_CSS = """
<style>
/* ---------- fondo general ---------- */
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(1100px 500px at 75% -10%, rgba(139, 92, 246, 0.10), transparent 60%),
        #0E0A1F;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMain"] { background: transparent; }

/* ---------- sidebar (más oscura que el lienzo) ---------- */
[data-testid="stSidebar"],
[data-testid="stSidebarContent"] {
    background-color: #0A0718 !important;
}
[data-testid="stSidebarContent"] {
    border-right: 1px solid rgba(139, 92, 246, 0.18);
}

/* ---------- tipografía ---------- */
h1, h2, h3 { color: #F3F0FF; letter-spacing: -0.01em; }
[data-testid="stCaptionContainer"], small { color: #9B93C9 !important; }
a { color: #A78BFA; }
code { color: #C4B5FD; }
hr { border-color: rgba(139, 92, 246, 0.22); }

/* ---------- métricas como cards ---------- */
div[data-testid="stMetric"] {
    background: linear-gradient(160deg, #1E1738 0%, #1A1430 100%);
    border: 1px solid rgba(139, 92, 246, 0.28);
    border-radius: 14px;
    padding: 14px 18px;
    box-shadow: 0 6px 22px rgba(10, 6, 30, 0.45);
}
div[data-testid="stMetric"] [data-testid="stMetricLabel"] p { color: #9B93C9; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #A78BFA; }

/* ---------- botones ---------- */
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, #8B5CF6 0%, #7C3AED 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(196, 181, 253, 0.45) !important;
    border-radius: 10px !important;
    box-shadow: 0 4px 18px rgba(139, 92, 246, 0.38);
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background: linear-gradient(135deg, #A78BFA 0%, #8B5CF6 100%) !important;
    box-shadow: 0 6px 24px rgba(139, 92, 246, 0.55);
    transform: translateY(-1px);
}
button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-secondaryFormSubmit"] {
    background: #1E1738 !important;
    color: #C4B5FD !important;
    border: 1px solid rgba(139, 92, 246, 0.40) !important;
    border-radius: 10px !important;
}
button[data-testid="stBaseButton-secondary"]:hover,
button[data-testid="stBaseButton-secondaryFormSubmit"]:hover {
    border-color: #A78BFA !important;
    color: #EDEBFF !important;
    box-shadow: 0 3px 14px rgba(139, 92, 246, 0.30);
}
button:disabled { opacity: 0.45; }

/* ---------- expanders y formularios como paneles ---------- */
[data-testid="stExpander"] {
    background-color: #181230;
    border: 1px solid rgba(139, 92, 246, 0.22) !important;
    border-radius: 12px !important;
}
[data-testid="stExpander"] summary { color: #C4B5FD; }
[data-testid="stForm"] {
    background-color: #16102B;
    border: 1px solid rgba(139, 92, 246, 0.22);
    border-radius: 14px;
    padding: 18px 20px;
}

/* ---------- inputs ---------- */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
    background-color: #14102B !important;
    color: #F3F0FF !important;
    border: 1px solid rgba(139, 92, 246, 0.30) !important;
    border-radius: 10px !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus {
    border-color: #8B5CF6 !important;
    box-shadow: 0 0 0 1px #8B5CF6, 0 0 16px rgba(139, 92, 246, 0.35) !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background-color: #14102B !important;
    border-color: rgba(139, 92, 246, 0.30) !important;
    border-radius: 10px !important;
}
[data-baseweb="select"] * { color: #F3F0FF; }
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background-color: #8B5CF6;
    box-shadow: 0 0 10px rgba(139, 92, 246, 0.6);
}
[data-testid="stCheckbox"] label, [data-testid="stRadio"] label { color: #DCD6F7; }

/* ---------- tabs ---------- */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid rgba(139, 92, 246, 0.22);
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    color: #9B93C9;
    border-radius: 8px 8px 0 0;
}
[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
    color: #EDEBFF;
    background-color: rgba(139, 92, 246, 0.14);
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: #8B5CF6;
}

/* ---------- alertas (info/success/warning/error) ---------- */
[data-testid="stAlert"] {
    border-radius: 12px !important;
    border: 1px solid rgba(139, 92, 246, 0.25);
    background-color: rgba(139, 92, 246, 0.08);
}
[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
    border-color: rgba(45, 212, 191, 0.40);
    background-color: rgba(45, 212, 191, 0.08);
}
[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {
    border-color: rgba(244, 63, 94, 0.45);
    background-color: rgba(244, 63, 94, 0.09);
}
[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {
    border-color: rgba(251, 191, 36, 0.40);
    background-color: rgba(251, 191, 36, 0.08);
}
[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {
    border-color: rgba(96, 165, 250, 0.40);
    background-color: rgba(96, 165, 250, 0.08);
}
[data-testid="stAlert"] p { color: #EDEBFF; }

/* ---------- scrollbars ---------- */
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-track { background: #0A0718; }
::-webkit-scrollbar-thumb {
    background: rgba(139, 92, 246, 0.35);
    border-radius: 8px;
}
::-webkit-scrollbar-thumb:hover { background: rgba(139, 92, 246, 0.55); }
</style>
"""


def inyectar_estilos():
    """Aplica la hoja de estilo oscuro-violeta de la app."""
    st.markdown(_CSS, unsafe_allow_html=True)


def descripcion(codigo):
    return DICCIONARIO_PROPOSICIONES.get(codigo, {}).get("desc", "Proposición no registrada")


def ejecutar_caso(numero):
    """Ejecuta uno de los tres casos formales a través del agente."""
    agente = AgenteSBC()
    agente.cargar_caso(numero)
    return agente.consultar()


def ejecutar_texto(texto):
    """Ejecuta una consulta escrita en lenguaje natural.

    El agente interpreta el texto (scanner de frases del dominio con greedy
    longest-match y detección de negación, ver motor_sbc/lenguaje.py) y el
    resultado incluye el parseo transparente de lo reconocido.
    """
    agente = AgenteSBC()
    agente.cargar_texto(texto)
    return agente.consultar()


def mostrar_parseo(parseo):
    """Render transparente de cómo el sistema interpretó el texto libre."""
    st.markdown("### Interpretación de la consulta")
    if not parseo["reconocidos"] and not parseo["negados"]:
        st.warning(
            "No se reconoció ningún hecho del dominio en el texto. "
            "Probá mencionar clima (frío, sol), tipo de clientes (familias, jóvenes), "
            "stock (faltantes, mercadería), eventos o proveedores."
        )
        return
    if parseo["reconocidos"]:
        st.markdown("**Hechos reconocidos** (se cargan en la memoria de trabajo):")
        for entrada in parseo["reconocidos"]:
            marca = " · _implicado_" if entrada.get("implicado") else ""
            st.markdown(
                f"- ✅ **{entrada['codigo']}** — {descripcion(entrada['codigo'])}{marca} "
                f"<br><small>reconocido en: “{entrada['frase']}”</small>",
                unsafe_allow_html=True,
            )
    if parseo["negados"]:
        st.markdown("**Descartados por negación** (NO se cargan):")
        for entrada in parseo["negados"]:
            st.markdown(
                f"- ❌ **{entrada['codigo']}** — {descripcion(entrada['codigo'])} "
                f"<br><small>negado en: “{entrada['frase']}”</small>",
                unsafe_allow_html=True,
            )
    st.caption(
        "La interpretación es determinista (coincidencia de frases del dominio, "
        "no un modelo de lenguaje): si algo no se reconoció como esperabas, "
        "reformulá la consulta con términos del glosario."
    )


def construir_hechos_personalizados(v):
    """Construye marcos y proposiciones a partir de las respuestas del formulario."""
    hechos = []

    horario_critico = "domingo_tarde" if v["dia"] == "domingo" and v["momento"] == "tarde" else "ninguno"
    hechos.append((
        MarcoContexto,
        dict(
            dia=v["dia"],
            momento=v["momento"],
            horario_critico=horario_critico,
            temperatura=v["temperatura"],
            clima=v["clima"],
            es_quincena=v["es_quincena"],
            evento=v["evento"],
            competencia=v["competencia"],
        ),
    ))
    if v["dia"] in ("sabado", "domingo"):
        # Sábado y domingo también son "fin de semana" (proposición A), igual
        # que en la carga interactiva de consola (carga_interactiva.py).
        hechos.append((MarcoContexto, dict(dia="fin_de_semana")))

    hechos.append((MarcoCliente, dict(tipo=v["tipo_cliente"], reservas=v["reservas"])))

    operacion = {}
    if v["tarea"] != "ninguna":
        operacion["tarea"] = v["tarea"]
    if v["comanda"] != "ninguna":
        operacion["comanda"] = v["comanda"]
    if v["quiebre_stock_critico"]:
        operacion["quiebre_stock_critico"] = True
    if v["tarea"] == "compra_diaria":
        operacion["duena_disponible"] = v["duena_disponible"]
    if operacion:
        hechos.append((MarcoOperacion, operacion))

    hechos.append((
        MarcoProveedor,
        dict(
            cercanos_abiertos=v["cercanos_abiertos"],
            carnicerias_abiertas=v["carnicerias_abiertas"],
            sostiene_precio=v["sostiene_precio"],
            precio_mas_barato=v["precio_mas_barato"],
        ),
    ))

    insumo = {}
    producto = v["producto"]
    if producto == "carne":
        insumo.update(nombre="carne", categoria="perecedero_diario", apariencia_carne=v["apariencia_carne"])
    elif producto == "otra_comida_diaria":
        insumo.update(nombre="comida_diaria", categoria="perecedero_diario")
    elif producto == "cerveza":
        insumo.update(nombre="cerveza")
    elif producto == "hielo":
        insumo.update(nombre="hielo")
    elif producto == "bebida_blanca_gaseosa_vino":
        insumo.update(categoria="bebidas_generales")
    elif producto == "pre_pizza_queso_jamon_salsa":
        insumo.update(categoria="pizza_y_aderezos")
    if v["aumento_costo_carne"]:
        insumo["aumento_costo_carne"] = True
    if v["aumento_costo_bebida"]:
        insumo["aumento_costo_bebida"] = True
    if insumo:
        hechos.append((MarcoInsumo, insumo))

    return con_simbolicos(hechos)


def ejecutar_personalizado(valores):
    """Ejecuta un escenario cargado desde el formulario."""
    agente = AgenteSBC()
    agente.cargar_marcos(construir_hechos_personalizados(valores))
    return agente.consultar()


def _render_agraph(grafo):
    """Render interactivo del grafo completo con streamlit-agraph.

    Estética "node-editor" oscura: tarjetas con borde coloreado por tipo
    sobre lienzo violeta-negro y aristas bezier azul brillante. El dict
    ``color`` y los kwargs extra pasan tal cual a vis-network (streamlit-
    agraph serializa ``Node/Edge.__dict__`` al DataSet y ``Config`` a las
    opciones globales de la red).
    """
    etiquetas = {}
    nodos = []
    for n in grafo["nodos"]:
        tipo = n["tipo"]
        etiquetas[n["id"]] = n["etiqueta"]
        titulo = n["etiqueta"]
        if n.get("ciclo"):
            titulo = f"{titulo} · ciclo {n['ciclo']}"
        borde = COLOR_ALERTA if n.get("alerta") else COLORES_TIPO.get(tipo, "#8B85B8")
        nodos.append(Node(
            id=n["id"],
            label=n["id"],
            title=titulo,
            shape="box",
            margin=9,
            borderWidth=1.6,
            borderWidthSelected=2.6,
            shapeProperties={"borderRadius": 7},
            color={
                "background": COLOR_NODO_FONDO,
                "border": borde,
                "highlight": {"background": COLOR_NODO_FONDO_HOVER, "border": borde},
                "hover": {"background": COLOR_NODO_FONDO_HOVER, "border": borde},
            },
            font={"color": COLOR_TEXTO_NODO, "size": 12, "face": "sans-serif"},
            shadow={"enabled": True, "color": "rgba(0,0,0,0.45)", "size": 8, "x": 0, "y": 2},
        ))
    aristas = []
    for a in grafo["aristas"]:
        kwargs = {
            "color": {
                "color": COLOR_ARISTA,
                "highlight": COLOR_ARISTA_HOVER,
                "hover": COLOR_ARISTA_HOVER,
                "inherit": False,
                "opacity": 0.9,
            },
            "width": 2.4 if a["tipo"] == "conclusion" else 1.8,
            "smooth": {"enabled": True, "type": "dynamic", "roundness": 0.5},
        }
        if a["tipo"] == "or":
            kwargs["dashes"] = [6, 5]
        if a["tipo"] == "conclusion":
            kwargs["label"] = str(a["ciclo"])
            kwargs["font"] = {
                "size": 10, "align": "top", "color": "#9B93C9",
                "background": "rgba(14, 10, 31, 0.85)",
            }
        aristas.append(Edge(source=a["origen"], target=a["destino"], **kwargs))

    config = Config(width=1000, height=480, directed=True, physics=True,
                    hierarchical=False, interaction={"hover": True})
    seleccionado = agraph(nodes=nodos, edges=aristas, config=config)
    if seleccionado:
        st.caption(f"Nodo seleccionado: {seleccionado} — {etiquetas.get(seleccionado, descripcion(seleccionado))}")


def mostrar_grafo(grafo, traza, nombre, run_id):
    """Render de un grafo con toggle interactivo o replay ciclo a ciclo."""
    if not grafo["nodos"]:
        if nombre == "decisiones":
            st.info("No hay cadena causal hacia acciones en esta consulta (grafo de decisiones vacío).")
        else:
            st.info("El grafo está vacío: no se declararon hechos simbólicos.")
        return

    interactivo = False
    if AGRAPH_DISPONIBLE:
        interactivo = st.checkbox(
            "Interactivo (grafo completo con física)",
            key=f"interactivo_{nombre}",
        )

    n_ciclos = len(traza)
    ciclo = None
    if n_ciclos == 0:
        if not interactivo:
            st.caption("Sin ciclos de inferencia: el grafo muestra solo los hechos iniciales.")
    else:
        # Replay paso a paso. El slider se clavea por ejecución para arrancar
        # cada corrida en el ciclo final; los botones mutan el estado ANTES de
        # crear el slider (regla de Streamlit: no se puede tocar el estado de un
        # widget ya instanciado en el mismo run). Los controles quedan montados
        # pero deshabilitados en modo interactivo: así el estado del widget
        # sobrevive al toggle y no quedan nodos huérfanos.
        key_ciclo = f"ciclo_{nombre}_{run_id}"
        if key_ciclo not in st.session_state:
            st.session_state[key_ciclo] = n_ciclos

        col_prev, col_next, _sep = st.columns([1, 1, 5])
        if col_prev.button("◀ Ciclo anterior", key=f"prev_{nombre}_{run_id}", disabled=interactivo):
            st.session_state[key_ciclo] = max(0, int(st.session_state[key_ciclo]) - 1)
        if col_next.button("Ciclo siguiente ▶", key=f"next_{nombre}_{run_id}", disabled=interactivo):
            st.session_state[key_ciclo] = min(n_ciclos, int(st.session_state[key_ciclo]) + 1)

        st.session_state[key_ciclo] = min(max(0, int(st.session_state[key_ciclo])), n_ciclos)
        ciclo = st.slider("Ciclo", 0, n_ciclos, key=key_ciclo, disabled=interactivo,
                          help="El replay por ciclo aplica a la vista estática")

        if not interactivo:
            if ciclo == 0:
                st.caption("Ciclo 0: solo los hechos iniciales declarados.")
            else:
                paso = traza[ciclo - 1]
                st.caption(f"Ciclo {ciclo}/{n_ciclos} — {paso['etiqueta']}: {paso['conclusion']}")

    if interactivo:
        _render_agraph(grafo)
    else:
        st.graphviz_chart(a_dot(grafo, hasta_ciclo=ciclo, titulo=f"Grafo de {nombre}"))


def mostrar_resultado(resultado, fuente, run_id):
    st.subheader("Resultado de la inferencia")
    st.caption(f"Resultado correspondiente a: {fuente}")

    if resultado.get("parseo") is not None:
        mostrar_parseo(resultado["parseo"])

    cols = st.columns(3)
    cols[0].metric("Reglas disparadas", len(resultado["reglas_disparadas"]))
    cols[1].metric("Proposiciones deducidas", len(resultado["deducidas"]))
    cols[2].metric("Hechos simbólicos iniciales", len(resultado["iniciales"]))

    st.markdown("**Memoria inicial simbólica:** " + (", ".join(resultado["iniciales"]) or "sin proposiciones"))

    traza = resultado["traza"]
    if not traza:
        st.info("El motor no disparó reglas con los hechos ingresados.")
    else:
        st.markdown("### Encadenamiento hacia adelante")
        for i, paso in enumerate(traza, start=1):
            es_alerta = paso.get("tipo") == "alerta"
            titulo = f"{i}. {paso['etiqueta']} — {paso['conclusion']}"
            if es_alerta:
                st.error(titulo)
            else:
                st.success(titulo)
            st.markdown(f"**Premisa:** {paso['premisa']}")
            deduce = ", ".join(paso.get("deduce") or ())
            st.caption(f"Forma lógica: {paso['formal'] or '—'} · deduce: {deduce or '—'}")

    if resultado["deducidas"]:
        st.markdown("### Proposiciones deducidas")
        for codigo in resultado["deducidas"]:
            st.markdown(f"- **{codigo}**: {descripcion(codigo)}")

    if resultado.get("preguntas_sugeridas"):
        st.markdown("### El motor quiere saber más")
        st.caption("Hay cadenas de inferencia casi completas: si confirmás estos hechos y volvés a consultar, el motor profundiza la recomendación.")
        for sug in resultado["preguntas_sugeridas"]:
            presentes = ", ".join(sug["presentes"])
            st.info(f"❓ **{sug['descripcion_faltante']}** — si se confirma, se activaría la regla R{sug['regla']} "
                    f"(ya se cumplen: {presentes})")

    certezas = resultado.get("certezas") or {}
    con_evidencia = [paso for paso in resultado["traza"]
                     if (certezas.get(str(paso["regla"])) or {}).get("certeza") is not None]
    if con_evidencia:
        st.markdown("### Certeza empírica (feedback histórico)")
        for paso in con_evidencia:
            s = certezas[str(paso["regla"])]
            st.caption(f"R{paso['regla']}: {s['certeza']:.0%} de éxito en {s['exitos'] + s['fracasos']} aplicaciones "
                       f"con resultado conocido · disparada {s['disparos']} veces")

    if resultado["traza"]:
        with st.expander("Registrar feedback de estas decisiones (mejora la base de conocimiento)"):
            st.caption("¿Aplicaste alguna recomendación? Contar qué pasó alimenta la certeza empírica y la revisión de reglas.")
            opciones = {f"R{p['regla']} — {p['conclusion'][:60]}": p["regla"] for p in resultado["traza"]}
            with st.form("form_feedback"):
                elegida = st.selectbox("Recomendación", list(opciones))
                aplicada = st.checkbox("La apliqué")
                resultado_fb = st.selectbox("¿Cómo resultó?", ["sin datos", "funcionó", "no funcionó"])
                nota = st.text_input("Nota (opcional)")
                if st.form_submit_button("Guardar feedback"):
                    registrar_feedback(
                        opciones[elegida], aplicada,
                        funciono=None if resultado_fb == "sin datos" else resultado_fb == "funcionó",
                        nota=nota, consulta_id=resultado.get("consulta_id"))
                    st.success("Feedback registrado: la certeza empírica se actualiza en la próxima consulta.")

    grafos = resultado.get("grafos")
    if grafos:
        st.markdown("### Grafos de la consulta")
        st.caption("Borde teal: hecho inicial · Azul: deducida · Dorado: acción · Violeta: regla · Rosa: alerta — tarjetas oscuras, aristas azul brillante")
        tab_inf, tab_dec = st.tabs(["Grafo de inferencia", "Grafo de decisiones"])
        with tab_inf:
            mostrar_grafo(grafos["inferencia"], traza, "inferencia", run_id)
        with tab_dec:
            mostrar_grafo(grafos["decisiones"], traza, "decisiones", run_id)

    with st.expander("Debug: datos crudos del resultado"):
        st.json(resultado)

    st.download_button(
        "Descargar traza JSON",
        data=json.dumps(resultado, ensure_ascii=False, indent=2, default=str),
        file_name="traza_inferencia_sbc.json",
        mime="application/json",
    )


def formulario_personalizado():
    with st.form("escenario_personalizado"):
        st.markdown("### Contexto del día")
        c1, c2, c3 = st.columns(3)
        dia = c1.selectbox("Día", ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo", "fin_de_semana"], index=0)
        momento = c2.selectbox("Momento", ["manana", "tarde", "noche"], index=0)
        temperatura = c3.selectbox("Temperatura", ["templado", "frio", "calido"])
        c4, c5, c6 = st.columns(3)
        clima = c4.selectbox("Clima", ["nublado", "soleado", "lluvioso"])
        es_quincena = c5.checkbox("Es quincena o cobro")
        evento = c6.selectbox("Evento", ["ninguno", "boca_river", "desfile_23_agosto"])
        competencia = st.selectbox("Competencia", ["normal", "alta", "baja"])

        st.markdown("### Clientes")
        c7, c8 = st.columns(2)
        tipo_cliente = c7.selectbox("Tipo de público", ["general", "familia", "jovenes", "ejecutivos"])
        reservas = c8.selectbox("Reservas", ["ninguna", "grupos_grandes", "mesas_chicas"])

        st.markdown("### Operación")
        c9, c10 = st.columns(2)
        tarea = c9.selectbox("Tarea en curso", ["ninguna", "compra_diaria", "ingreso_mercaderia", "llegada_mercaderia"])
        comanda = c10.selectbox("Comanda ingresada", ["ninguna", "carne", "sandwiches", "bebidas"])
        c11, c12 = st.columns(2)
        quiebre = c11.checkbox("Hay faltante crítico de insumo")
        duena_disponible = c12.checkbox("La dueña está disponible", value=True)

        st.markdown("### Proveedores")
        c13, c14 = st.columns(2)
        cercanos = c13.checkbox("Negocios cercanos abiertos", value=True)
        carnicerias = c14.checkbox("Carnicerías abiertas", value=True)
        c15, c16 = st.columns(2)
        sostiene = c15.checkbox("El local favorito sostiene el precio", value=True)
        mas_barato = c16.checkbox("Otro local tiene precio más barato")

        st.markdown("### Insumos y precios")
        producto = st.selectbox(
            "Producto que se está manejando",
            ["ninguno", "carne", "otra_comida_diaria", "cerveza", "hielo", "bebida_blanca_gaseosa_vino", "pre_pizza_queso_jamon_salsa"],
        )
        apariencia = st.selectbox("Apariencia de la carne", ["normal", "color_oscuro"])
        c17, c18 = st.columns(2)
        costo_carne = c17.checkbox("Aumentó el costo de la carne")
        costo_bebida = c18.checkbox("Aumentó el costo de la bebida")

        enviado = st.form_submit_button("Ejecutar motor de inferencia", type="primary")

    if not enviado:
        return None

    return {
        "dia": dia,
        "momento": momento,
        "temperatura": temperatura,
        "clima": clima,
        "es_quincena": es_quincena,
        "evento": evento,
        "competencia": competencia,
        "tipo_cliente": tipo_cliente,
        "reservas": reservas,
        "tarea": tarea,
        "comanda": comanda,
        "quiebre_stock_critico": quiebre,
        "duena_disponible": duena_disponible,
        "cercanos_abiertos": cercanos,
        "carnicerias_abiertas": carnicerias,
        "sostiene_precio": sostiene,
        "precio_mas_barato": mas_barato,
        "producto": producto,
        "apariencia_carne": apariencia,
        "aumento_costo_carne": costo_carne,
        "aumento_costo_bebida": costo_bebida,
    }


def main():
    st.set_page_config(page_title="SBC Inventarios Gastronómicos", page_icon="🍽️", layout="wide")
    inyectar_estilos()
    st.title("🍽️ SBC para Optimización de Inventarios Gastronómicos")
    st.caption("Paquete `motor_sbc` (AgenteSBC) · motor Experta · 66 proposiciones · 30 reglas · encadenamiento hacia adelante")

    if not REGLAS_AB_CARGADAS:
        st.warning("No se cargó reglas_modulos_a_b.py; el motor quedaría limitado a las reglas de demostración.")

    with st.sidebar:
        st.header("Modo de ejecución")
        modo = st.radio("Seleccionar entrada", ["Lenguaje natural", "Casos formales", "Escenario personalizado"])
        st.divider()
        st.markdown("**Trazabilidad**")
        st.markdown("Cada recomendación muestra premisa, conclusión, regla y forma lógica. Los grafos permiten replay por ciclo o exploración interactiva.")
        st.markdown("**Limitación conocida**")
        st.caption("R26 y R27 pueden activarse juntas si coexisten negocios cercanos abiertos y carnicerías cerradas; el informe final lo deja como trabajo futuro.")
        if not AGRAPH_DISPONIBLE:
            st.divider()
            st.caption("`streamlit-agraph` no está instalado: los grafos se renderizan solo en modo estático (Graphviz). Instalalo para la vista interactiva.")

    st.session_state.setdefault("run_id", 0)

    resultado, fuente = None, None
    if modo == "Lenguaje natural":
        st.markdown("### Consultá al motor en lenguaje natural")
        st.caption(
            "Escribí la situación del día con tus palabras: el sistema interpreta el texto, "
            "te muestra qué hechos reconoció y ejecuta el motor de inferencia con ellos."
        )
        with st.expander("Ejemplos de consultas"):
            st.markdown(
                "- *Hoy hace frío y vienen familias con niños*\n"
                "- *Es quincena, hace calor y hay reservas de grupos grandes de jóvenes*\n"
                "- *Es domingo por la tarde, las carnicerías están cerradas y no tengo carne*\n"
                "- *Hay partido de Boca y la competencia está alta*\n"
                "- *Me quedé sin cerveza y los negocios cercanos están abiertos*\n"
                "- *La carne está oscura y aumentó el costo de la bebida*"
            )
        texto = st.text_area(
            "Situación del día",
            placeholder="Ej.: hoy hace frío, es domingo y vienen familias con niños…",
            height=100,
        )
        if st.button("Consultar al motor de inferencia", type="primary", disabled=not texto.strip()):
            with st.spinner("Interpretando la consulta y ejecutando el motor..."):
                resultado = ejecutar_texto(texto.strip())
                fuente = f'Lenguaje natural: "{texto.strip()}"'
    elif modo == "Casos formales":
        numero = st.selectbox("Caso de uso", [1, 2, 3], format_func=lambda n: CASOS[n]["titulo"])
        caso = CASOS[numero]
        st.info(
            f"Hechos iniciales: {', '.join(caso['iniciales'])}. "
            f"Núcleo esperado: {', '.join(caso['esperadas'])}."
            + (f" {caso.get('nota')}" if caso.get("nota") else "")
        )
        if st.button("Ejecutar caso con motor real", type="primary"):
            with st.spinner("Ejecutando encadenamiento hacia adelante..."):
                resultado = ejecutar_caso(numero)
                fuente = caso["titulo"]
    else:
        valores = formulario_personalizado()
        if valores is not None:
            with st.spinner("Ejecutando encadenamiento hacia adelante..."):
                resultado = ejecutar_personalizado(valores)
                fuente = "Escenario personalizado"

    if resultado is not None:
        st.session_state["run_id"] += 1
        st.session_state["ultimo_resultado"] = {"resultado": resultado, "fuente": fuente}

    ultimo = st.session_state.get("ultimo_resultado")
    if ultimo is not None:
        mostrar_resultado(ultimo["resultado"], ultimo["fuente"], st.session_state["run_id"])

    with st.sidebar:
        st.divider()
        with st.expander("📊 Aprendizaje de la base"):
            stats = estadisticas_reglas()
            if not stats:
                st.caption("Todavía no hay evidencia acumulada.")
            else:
                filas = sorted(stats.items(), key=lambda kv: -kv[1]["disparos"])[:8]
                for numero, s in filas:
                    cert = f" · éxito {s['certeza']:.0%}" if s.get("certeza") is not None else ""
                    st.caption(f"R{numero}: {s['disparos']} disparos · {s['aplicadas']} aplicadas{cert}")
            recientes = ultimas_consultas(5)
            if recientes:
                st.caption(f"{len(recientes)} consultas recientes registradas.")


if __name__ == "__main__":
    main()
