"""
Módulo de Reglas Lógicas: Módulos A y B
Trabajo de Campo - Inteligencia del Conocimiento (InCo 2026)
Punto 3: Ingeniero de Reglas Lógicas 1

Implementa:
- Módulo A: Predicción de Demanda y Menú (R1 a R11)
- Módulo B: Compras y Prioridades (R12 a R18)

Nota: la clase MotorModulosAB es la misma que está en el notebook
"IC2026 - Trabajo de Campo - G2.ipynb"; acá se guarda como módulo .py para que
`motor_completo.py` la importe junto con los módulos C, D y E.
"""

from .marcos import (
    KnowledgeEngine, Rule, Fact, Contexto, Cliente, Insumo,
    Proveedor, Operacion, HechoSimbolico, OR, AND, NOT,
    cargar_caso_1, cargar_caso_2
)

class MotorModulosAB(KnowledgeEngine):
    """
    Punto 3: Ingeniero de Reglas Lógicas 1 (Módulos A y B: R1 a R18).
    """

    # --- MÓDULO A: Predicción de Demanda y Menú (R1 a R11) ---

    @Rule(
        OR(
            Contexto(dia="fin_de_semana"),
            Contexto(dia="domingo"),
            HechoSimbolico(codigo="A"),
            HechoSimbolico(codigo="B")
        ),
        NOT(HechoSimbolico(codigo="C")),
        NOT(HechoSimbolico(codigo="D")),
        salience=20
    )
    def r01_demanda_fin_de_semana(self):
        print(" -> [FIRE R1] Fin de semana/Domingo: Aumentar compra (C) y surtir mañana, tarde y noche (D).")
        self.declare(HechoSimbolico(codigo="C", desc="Aumentar compra de mercadería", valor=True))
        self.declare(HechoSimbolico(codigo="D", desc="Surtir para mañana, tarde y noche", valor=True))

    @Rule(
        OR(Contexto(evento="boca_river"), HechoSimbolico(codigo="E")),
        NOT(HechoSimbolico(codigo="F")),
        salience=19
    )
    def r02_partido_turnos(self):
        print(" -> [FIRE R2] Partido Boca/River: Planificar turnos temprano y tarde (F).")
        self.declare(HechoSimbolico(codigo="F", desc="Planificar turnos temprano y tarde", valor=True))

    @Rule(
        OR(Contexto(evento="boca_river"), HechoSimbolico(codigo="E")),
        NOT(HechoSimbolico(codigo="G")),
        NOT(HechoSimbolico(codigo="H")),
        salience=18
    )
    def r03_partido_bebidas(self):
        print(" -> [FIRE R3] Partido Boca/River: Comprar bebidas gradualmente (G) y no de golpe (H).")
        self.declare(HechoSimbolico(codigo="G", desc="Comprar bebidas de forma gradual", valor=True))
        self.declare(HechoSimbolico(codigo="H", desc="No comprar bebidas de golpe", valor=True))

    @Rule(
        OR(Contexto(evento="desfile_23_agosto"), HechoSimbolico(codigo="I")),
        OR(Contexto(competencia="alta"), HechoSimbolico(codigo="J")),
        NOT(HechoSimbolico(codigo="K")),
        NOT(HechoSimbolico(codigo="L")),
        salience=17
    )
    def r04_desfile_competencia(self):
        print(" -> [FIRE R4] Desfile 23 de Agosto y competencia alta: Reducir demanda (K) y evitar sobrestock (L).")
        self.declare(HechoSimbolico(codigo="K", desc="Reducir expectativa de demanda", valor=True))
        self.declare(HechoSimbolico(codigo="L", desc="Evitar sobrestock", valor=True))

    @Rule(
        OR(Contexto(temperatura="frio"), HechoSimbolico(codigo="M")),
        NOT(HechoSimbolico(codigo="N")),
        salience=16
    )
    def r05_frio_sopas(self):
        print(" -> [FIRE R5] Temperatura fría: Ofrecer menú caliente y sopas (N).")
        self.declare(HechoSimbolico(codigo="N", desc="Ofrecer menú caliente (sopas)", valor=True))

    @Rule(
        OR(Contexto(temperatura="frio"), HechoSimbolico(codigo="M")),
        NOT(HechoSimbolico(codigo="O")),
        NOT(HechoSimbolico(codigo="P")),
        salience=15
    )
    def r06_frio_habitual(self):
        print(" -> [FIRE R6] Temperatura fría: Mantener menú habitual (O) y ofrecer sándwiches/pizzas (P).")
        self.declare(HechoSimbolico(codigo="O", desc="Mantener menú habitual", valor=True))
        self.declare(HechoSimbolico(codigo="P", desc="Ofrecer sándwiches y pizzas", valor=True))

    @Rule(
        OR(Contexto(es_quincena=True), HechoSimbolico(codigo="Q")),
        OR(Contexto(clima="soleado"), HechoSimbolico(codigo="R")),
        OR(Cliente(reservas="grupos_grandes"), HechoSimbolico(codigo="S")),
        NOT(HechoSimbolico(codigo="T")),
        salience=14
    )
    def r07_quincena_sol_grupos(self):
        print(" -> [FIRE R7] Quincena + sol + grupos grandes: Comportamiento Alta Bebida / Baja Comida (T).")
        self.declare(HechoSimbolico(codigo="T", desc="Comportamiento es Alta Bebida y Baja Comida", valor=True))
        self.declare(Cliente(comportamiento="alta_bebida_baja_comida"))

    @Rule(
        OR(Cliente(comportamiento="alta_bebida_baja_comida"), HechoSimbolico(codigo="T")),
        NOT(HechoSimbolico(codigo="U")),
        salience=13
    )
    def r08_alta_bebida_destilados(self):
        print(" -> [FIRE R8] Alta bebida/baja comida: Aumentar compra de destilados y snacks (U).")
        self.declare(HechoSimbolico(codigo="U", desc="Aumentar compra de destilados y snacks", valor=True))

    @Rule(
        OR(Cliente(comportamiento="alta_bebida_baja_comida"), HechoSimbolico(codigo="T")),
        NOT(HechoSimbolico(codigo="V")),
        salience=12
    )
    def r09_baja_comida_vegetales(self):
        print(" -> [FIRE R9] Alta bebida/baja comida: Reducir compra de vegetales (V).")
        self.declare(HechoSimbolico(codigo="V", desc="Reducir compra de vegetales", valor=True))

    @Rule(
        OR(Cliente(tipo="familia"), HechoSimbolico(codigo="W")),
        NOT(HechoSimbolico(codigo="X")),
        salience=11
    )
    def r10_cliente_familia(self):
        print(" -> [FIRE R10] Cliente Familia: Preferencia por Menú al plato (X).")
        self.declare(HechoSimbolico(codigo="X", desc="Preferencia es Menú al plato", valor=True))
        self.declare(Cliente(preferencia="menu_al_plato"))

    @Rule(
        OR(Cliente(tipo="jovenes"), HechoSimbolico(codigo="Y")),
        NOT(HechoSimbolico(codigo="Z")),
        salience=10
    )
    def r11_cliente_jovenes(self):
        print(" -> [FIRE R11] Cliente Jóvenes: Preferencia por Bebidas y sándwiches (Z).")
        self.declare(HechoSimbolico(codigo="Z", desc="Preferencia es Bebidas y sándwiches", valor=True))
        self.declare(Cliente(preferencia="bebidas_y_sandwiches"))

    # --- MÓDULO B: Compras y Prioridades (R12 a R18) ---

    @Rule(
        OR(Insumo(nombre="cerveza"), HechoSimbolico(codigo="AA")),
        NOT(HechoSimbolico(codigo="AB")),
        salience=9
    )
    def r12_prioridad_cerveza(self):
        print(" -> [FIRE R12] Insumo Cerveza: Prioridad Alta y rotación muy rápida (AB).")
        self.declare(HechoSimbolico(codigo="AB", desc="Prioridad de compra es Alta y Rotación muy rápida", valor=True))

    @Rule(
        OR(Insumo(categoria="pizza_y_aderezos"), HechoSimbolico(codigo="AC")),
        NOT(HechoSimbolico(codigo="AD")),
        salience=8
    )
    def r13_prioridad_pizzas(self):
        print(" -> [FIRE R13] Insumos de pizza/aderezos: Prioridad Alta y rotación rápida (AD).")
        self.declare(HechoSimbolico(codigo="AD", desc="Prioridad de compra es Alta y Rotación rápida", valor=True))

    @Rule(
        OR(Operacion(tarea="compra_diaria"), HechoSimbolico(codigo="AE")),
        NOT(HechoSimbolico(codigo="AF")),
        salience=7
    )
    def r14_compra_diaria_mercados(self):
        print(" -> [FIRE R14] Compra diaria: Desplazarse a mercados favoritos (AF).")
        self.declare(HechoSimbolico(codigo="AF", desc="Desplazarse a mercados favoritos", valor=True))

    @Rule(
        OR(Operacion(tarea="compra_diaria"), HechoSimbolico(codigo="AE")),
        NOT(HechoSimbolico(codigo="AG")),
        salience=6
    )
    def r15_compra_diaria_pagos(self):
        print(" -> [FIRE R15] Compra diaria: Pagar con efectivo, transferencia o tarjeta (AG).")
        self.declare(HechoSimbolico(codigo="AG", desc="Pagar con Efectivo, Transferencia o Tarjeta", valor=True))

    @Rule(
        OR(Operacion(duena_disponible=False), HechoSimbolico(codigo="AH")),
        NOT(HechoSimbolico(codigo="AI")),
        salience=5
    )
    def r16_delegacion_compra(self):
        print(" -> [FIRE R16] Dueña no disponible: Delegar compra a Encargada de caja (AI).")
        self.declare(HechoSimbolico(codigo="AI", desc="Delegar compra a Encargada de caja", valor=True))

    @Rule(
        OR(
            Insumo(nombre="hielo"),
            Insumo(nombre="cerveza"),
            HechoSimbolico(codigo="AJ"),
            HechoSimbolico(codigo="AA")
        ),
        NOT(HechoSimbolico(codigo="AK")),
        salience=4
    )
    def r17_proveedores_fijos(self):
        print(" -> [FIRE R17] Hielo o Cerveza: Comprar a Proveedores Fijos (AK).")
        self.declare(HechoSimbolico(codigo="AK", desc="Origen de compra son Proveedores Fijos", valor=True))

    @Rule(
        OR(Proveedor(sostiene_precio=False), HechoSimbolico(codigo="AL")),
        OR(Proveedor(precio_mas_barato=True), HechoSimbolico(codigo="AM")),
        NOT(HechoSimbolico(codigo="AN")),
        salience=3
    )
    def r18_cambio_proveedor(self):
        print(" -> [FIRE R18] Local favorito sube precio y otro está más barato: Cambiar de proveedor (AN).")
        self.declare(HechoSimbolico(codigo="AN", desc="Cambiar de local/proveedor", valor=True))


if __name__ == "__main__":
    for cargar_escenario in (cargar_caso_1, cargar_caso_2):
        print("\n" + "=" * 60)
        motor_ab = MotorModulosAB()
        motor_ab.reset()
        for hecho in cargar_escenario():
            motor_ab.declare(hecho)
        motor_ab.run()
