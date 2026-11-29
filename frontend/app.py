"""
Frontend Streamlit del Sistema Basado en Conocimiento (SBC) para inventarios gastronómicos.

Esta interfaz ejecuta el motor real de Experta definido en implementacion/:
marcos.py + reglas_modulos_a_b.py + reglas_modulos_c_d_e.py + motor_completo.py.
"""

import contextlib
import io
import json
import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
IMPLEMENTACION_DIR = ROOT_DIR / "implementacion"
if str(IMPLEMENTACION_DIR) not in sys.path:
    sys.path.insert(0, str(IMPLEMENTACION_DIR))

from explicacion import ESTADO, reiniciar  # noqa: E402
from interfaz import con_simbolicos  # noqa: E402
from marcos import (  # noqa: E402
    DICCIONARIO_PROPOSICIONES,
    MarcoCliente,
    MarcoContexto,
    MarcoInsumo,
    MarcoOperacion,
    MarcoProveedor,
    cargar_caso_1,
    cargar_caso_2,
    cargar_caso_3,
)
from motor_completo import MotorCompleto, REGLAS_AB_CARGADAS  # noqa: E402


CASOS = {
    1: {
        "titulo": "Caso 1: clima frío y público familiar",
        "loader": cargar_caso_1,
        "iniciales": ["M", "W"],
        "esperadas": ["N", "O", "P", "X"],
    },
    2: {
        "titulo": "Caso 2: quincena, sol y grupos grandes",
        "loader": cargar_caso_2,
        "iniciales": ["Q", "R", "S"],
        "esperadas": ["T", "U", "V"],
    },
    3: {
        "titulo": "Caso 3: crisis un domingo por la tarde",
        "loader": cargar_caso_3,
        "iniciales": ["BC", "BF", "BG"],
        "esperadas": ["BH"],
        "nota": "Con el motor completo también se dispara R1 porque el día es domingo; se deducen además C y D.",
    },
}


def _codigos_en_memoria(motor):
    """Devuelve los códigos simbólicos presentes en memoria en orden de declaración."""
    codigos = []
    for fact_id in sorted(motor.facts):
        hecho = motor.facts[fact_id]
        codigo = hecho.get("codigo") if hasattr(hecho, "get") else None
        if codigo and codigo not in codigos:
            codigos.append(codigo)
    return codigos


def _empaquetar_resultado(motor, salida, iniciales):
    codigos_memoria = _codigos_en_memoria(motor)
    deducidas = [codigo for codigo in codigos_memoria if codigo not in iniciales]
    return {
        "traza": list(ESTADO.traza),
        "salida_tecnica": salida,
        "iniciales": list(iniciales),
        "deducidas": deducidas,
        "memoria": codigos_memoria,
    }


def ejecutar_caso(numero):
    """Ejecuta uno de los tres casos formales con el motor unificado."""
    caso = CASOS[numero]
    motor = MotorCompleto()
    reiniciar()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        motor.reset()
        for hecho in caso["loader"]():
            motor.declare(hecho)
        motor.run(steps=500)
    return _empaquetar_resultado(motor, buffer.getvalue(), caso["iniciales"])


def construir_hechos_personalizados(v):
    """Construye marcos y proposiciones a partir de las respuestas de la interfaz."""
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
    """Ejecuta un escenario cargado desde la interfaz."""
    hechos = construir_hechos_personalizados(valores)
    iniciales = [h.get("codigo") for h in hechos if hasattr(h, "get") and h.get("codigo")]

    motor = MotorCompleto()
    reiniciar()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        motor.reset()
        for hecho in hechos:
            motor.declare(hecho)
        motor.run(steps=500)
    return _empaquetar_resultado(motor, buffer.getvalue(), iniciales)


def descripcion(codigo):
    return DICCIONARIO_PROPOSICIONES.get(codigo, {}).get("desc", "Proposición no registrada")


def mostrar_resultado(resultado):
    st.subheader("Resultado de la inferencia")

    cols = st.columns(3)
    cols[0].metric("Reglas disparadas", len(resultado["traza"]))
    cols[1].metric("Proposiciones deducidas", len(resultado["deducidas"]))
    cols[2].metric("Hechos simbólicos iniciales", len(resultado["iniciales"]))

    st.markdown("**Memoria inicial simbólica:** " + (", ".join(resultado["iniciales"]) or "sin proposiciones"))

    if not resultado["traza"]:
        st.info("El motor no disparó reglas con los hechos ingresados.")
    else:
        st.markdown("### Encadenamiento hacia adelante")
        for i, paso in enumerate(resultado["traza"], start=1):
            es_alerta = paso["regla"] in (27, 28)
            titulo = f"{i}. R{paso['regla']} — {paso['conclusion']}"
            if es_alerta:
                st.error(titulo)
            else:
                st.success(titulo)
            st.markdown(f"**Premisa:** {paso['premisa']}")
            st.caption(f"Forma lógica: {paso['formal']} · etiqueta interna: {paso['etiqueta']}")

    if resultado["deducidas"]:
        st.markdown("### Proposiciones deducidas")
        for codigo in resultado["deducidas"]:
            st.markdown(f"- **{codigo}**: {descripcion(codigo)}")

    with st.expander("Salida técnica del motor"):
        st.code(resultado["salida_tecnica"] or "(sin salida)", language="text")

    exportable = json.dumps(resultado, ensure_ascii=False, indent=2)
    st.download_button(
        "Descargar traza JSON",
        data=exportable,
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
    st.title("🍽️ SBC para Optimización de Inventarios Gastronómicos")
    st.caption("Motor real de producción Experta · 66 proposiciones · 30 reglas · encadenamiento hacia adelante")

    if not REGLAS_AB_CARGADAS:
        st.warning("No se cargó reglas_modulos_a_b.py; el motor quedaría limitado a las reglas de demostración.")

    with st.sidebar:
        st.header("Modo de ejecución")
        modo = st.radio("Seleccionar entrada", ["Casos formales", "Escenario personalizado"])
        st.divider()
        st.markdown("**Trazabilidad**")
        st.markdown("Cada recomendación muestra premisa, conclusión, regla y forma lógica.")
        st.markdown("**Limitación conocida**")
        st.caption("R26 y R27 pueden activarse juntas si coexisten negocios cercanos abiertos y carnicerías cerradas; el informe final lo deja como trabajo futuro.")

    resultado = None
    if modo == "Casos formales":
        numero = st.selectbox("Caso de uso", [1, 2, 3], format_func=lambda n: CASOS[n]["titulo"])
        caso = CASOS[numero]
        st.info(
            f"Hechos iniciales: {', '.join(caso['iniciales'])}. "
            f"Núcleo esperado: {', '.join(caso['esperadas'])}."
            + (f" {caso.get('nota', '')}" if caso.get("nota") else "")
        )
        if st.button("Ejecutar caso con motor real", type="primary"):
            with st.spinner("Ejecutando encadenamiento hacia adelante..."):
                resultado = ejecutar_caso(numero)
    else:
        valores = formulario_personalizado()
        if valores is not None:
            with st.spinner("Ejecutando encadenamiento hacia adelante..."):
                resultado = ejecutar_personalizado(valores)

    if resultado is not None:
        st.session_state["ultimo_resultado"] = resultado

    if "ultimo_resultado" in st.session_state:
        mostrar_resultado(st.session_state["ultimo_resultado"])


if __name__ == "__main__":
    main()
