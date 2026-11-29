# 03 – Base de Reglas de Producción

La base contiene **30 reglas** organizadas en cinco módulos. La implementación completa está en el paquete `motor_sbc` (`backend/motor_sbc/`):

* `reglas_modulos_a_b.py` → R1–R18, clase `MotorModulosAB`;
* `reglas_modulos_c_d_e.py` → R19–R30, clase `MotorModulosCDE`;
* `motor_completo.py` → integración en `MotorCompleto`.

La tabla formal equivalente en código (`REGLAS_FORMAL`, usada por los grafos de inferencia) está en `grafos.py` — ver [doc 09](09_grafos_de_inferencia.md).

## Módulo A – Predicción de demanda y menú

| Regla | Forma lógica | Significado |
|---|---|---|
| R1 | `A ∨ B → C ∧ D` | Fin de semana o domingo: aumentar compra y surtir mañana, tarde y noche. |
| R2 | `E → F` | Partido Boca/River: planificar turnos temprano y tarde. |
| R3 | `E → G ∧ H` | Partido Boca/River: comprar bebidas gradualmente, no de golpe. |
| R4 | `I ∧ J → K ∧ L` | Desfile y competencia alta: reducir expectativa y evitar sobrestock. |
| R5 | `M → N` | Frío: ofrecer menú caliente/sopas. |
| R6 | `M → O ∧ P` | Frío: mantener menú habitual y ofrecer sándwiches/pizzas. |
| R7 | `Q ∧ R ∧ S → T` | Quincena, sol y grupos grandes: alta bebida y baja comida. |
| R8 | `T → U` | Alta bebida: aumentar destilados y snacks. |
| R9 | `T → V` | Alta bebida/baja comida: reducir vegetales. |
| R10 | `W → X` | Cliente familia: preferencia por menú al plato. |
| R11 | `Y → Z` | Cliente joven: preferencia por bebidas y sándwiches. |

## Módulo B – Compras y proveedores

| Regla | Forma lógica | Significado |
|---|---|---|
| R12 | `AA → AB` | Cerveza: prioridad alta y rotación muy rápida. |
| R13 | `AC → AD` | Pre-pizza/queso/jamón/salsa: prioridad alta y rotación rápida. |
| R14 | `AE → AF` | Compra diaria: ir a mercados favoritos. |
| R15 | `AE → AG` | Compra diaria: pagar con efectivo, transferencia o tarjeta. |
| R16 | `AH → AI` | Dueña no disponible: delegar compra en encargada de caja. |
| R17 | `AJ ∨ AA → AK` | Hielo o cerveza: comprar a proveedores fijos. |
| R18 | `AL ∧ AM → AN` | Si el local favorito no sostiene precio y otro es más barato: cambiar proveedor. |

## Módulo C – Almacenamiento y conservación

| Regla | Forma lógica | Significado |
|---|---|---|
| R19 | `AO → AP` | Bebidas blancas/gaseosas/vino: almacenar en depósito. |
| R20 | `AQ → AR` | Mercadería nueva: aplicar PEPS/FIFO, nuevo atrás y viejo adelante. |
| R21 | `AS → AT` | Carne/comida diaria: guardado corto y compra diaria. |
| R22 | `AU → AV ∧ AW` | Carne: separar en porciones con folex y registrar el estado intermedio “carne en folex”. |
| R23 | `AW → AX` | Carne en folex: congelar. |
| R24 | `AY → AZ` | Comanda de carne: sacar porción congelada directo a plancha. |
| R25 | `BA → BB` | Llega mercadería: acomodar y conservar para horas pico. |

La conclusión `AW` de R22 es una decisión de implementación documentada en el informe final: evita el deadlock entre “carne” y “congelar”.

## Módulo D – Crisis operativas

| Regla | Forma lógica | Significado |
|---|---|---|
| R26 | `BC ∧ BD → BE` | Faltante crítico y negocios cercanos abiertos: mandar empleado a comprar. |
| R27 | `BC ∧ BF ∧ BG → BH` | Faltante crítico, domingo por la tarde y carnicerías cerradas: dar de baja y ofrecer alternativa. |

R27 tiene mayor prioridad que R26, pero no la inhibe lógicamente. En escenarios mixtos ambas pueden dispararse; ver [doc 06](06_auditoria_bucles_deadlocks.md).

## Módulo E – Mermas y ajuste de precios

| Regla | Forma lógica | Significado |
|---|---|---|
| R28 | `BI → BJ` | Carne oscura: separarla de venta y cocinarla para animales de la calle. |
| R29 | `BK → BL` | Aumenta costo de carne: aumentar precio del plato. |
| R30 | `BM → BN` | Aumenta costo de bebida: mantener precio de venta. |

## Control de ejecución implementado

* Cada regla incluye una guarda `NOT` sobre su conclusión simbólica.
* Las prioridades reproducen el orden esperado de los casos formales.
* R28 tiene prioridad máxima por seguridad alimentaria.
* R27 tiene prioridad superior a R26 porque representa la decisión más restrictiva en crisis.
* `motor.run(steps=500)` actúa como tope operativo de seguridad.

## Correspondencia código/formalización

Las funciones de reglas usan nombres `rNN_descripcion`, lo que permite al módulo de explicación asociarlas con el número formal. La tabla usa numeración humana R1–R30; el informe también muestra etiquetas internas tipo `R_A`, `R_E`, etc., generadas por el módulo de explicación.
