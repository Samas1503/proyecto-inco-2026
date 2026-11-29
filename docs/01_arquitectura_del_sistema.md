# 01 – Arquitectura del Sistema Basado en Conocimiento

## 1. Propósito

El sistema asiste la operación diaria de un restaurante recomendando acciones de compra, almacenamiento, manipulación de insumos, respuesta ante crisis y ajuste de precios. El conocimiento proviene de educciones realizadas con la encargada/experta del dominio.

El sistema no calcula cantidades numéricas de inventario: infiere **decisiones cualitativas** a partir del contexto, la clientela, la operación, los proveedores y el estado de insumos.

## 2. Decisión de inferencia

Se adoptó **encadenamiento hacia adelante** porque la operatoria parte de observaciones del día:

```text
hechos observables → reglas aplicables → nuevos hechos/decisiones → nuevas reglas aplicables
```

No se parte de una hipótesis a demostrar, por lo que el encadenamiento hacia atrás no era el formalismo natural. La implementación usa **Experta 1.9.4**, un motor de producción inspirado en CLIPS con memoria de trabajo, agenda, red Rete, prioridades `salience` y condiciones `AND/OR/NOT`.

## 3. Representación híbrida

El sistema combina dos niveles:

1. **Marcos de Minsky** (`MarcoContexto`, `MarcoCliente`, `MarcoInsumo`, `MarcoProveedor`, `MarcoOperacion`), que agrupan ranuras del dominio.
2. **Proposiciones simbólicas** (`HechoSimbolico`), que representan directamente los códigos formales `A–BN`.

Las reglas aceptan ambas representaciones. Por ejemplo, R5 se activa por:

```python
Contexto(temperatura="frio")
# o
HechoSimbolico(codigo="M")
```

Esto permitió trabajar en paralelo la formalización proposicional y el modelo semántico de marcos.

## 4. Arquitectura de archivos

```text
┌──────────────────────────────────────────────────────────────┐
│ Interfaces                                                   │
│  implementacion/interfaz.py     consola                      │
│  frontend/app.py                Streamlit                    │
└───────────────────────┬──────────────────────────────────────┘
                        │ construyen/declaran hechos
┌───────────────────────▼──────────────────────────────────────┐
│ Motor unificado                                              │
│  implementacion/motor_completo.py                            │
│  class MotorCompleto(MotorModulosCDE, MotorModulosAB)        │
└───────────────┬───────────────────────────────┬──────────────┘
                │                               │
┌───────────────▼───────────────┐   ┌───────────▼──────────────┐
│ reglas_modulos_a_b.py         │   │ reglas_modulos_c_d_e.py  │
│ R1–R18                        │   │ R19–R30                  │
│ demanda, compras, proveedores │   │ stock, crisis, mermas    │
└───────────────┬───────────────┘   └───────────┬──────────────┘
                └───────────────┬───────────────┘
┌───────────────────────────────▼──────────────────────────────┐
│ marcos.py                                                    │
│ diccionario A–BN, marcos, aliases, cargadores WM0, parche    │
└───────────────────────────────┬──────────────────────────────┘
                                │ instrumenta reglas
┌───────────────────────────────▼──────────────────────────────┐
│ explicacion.py                                               │
│ catálogo de premisas/conclusiones, traza, resumen, alertas   │
└──────────────────────────────────────────────────────────────┘
```

## 5. Ciclo de ejecución

1. La interfaz construye hechos de marco y/o proposiciones.
2. `MotorCompleto.reset()` limpia memoria y agenda.
3. `explicacion.reiniciar()` limpia la traza de explicación.
4. La interfaz declara los hechos con `motor.declare(...)`.
5. `motor.run(steps=500)` ejecuta el ciclo de producción:
   * equiparación;
   * formación del conjunto de conflicto;
   * resolución por prioridad/refracción;
   * disparo y aserción de conclusiones.
6. El módulo de explicación registra cada disparo en `ESTADO.traza`.
7. La interfaz muestra traza, proposiciones deducidas y memoria final.

El tope `steps=500` es una protección operativa ante bucles accidentales introducidos por reglas futuras.

## 6. Resolución de conflictos y anti-duplicación

Dos mecanismos conviven:

* `salience`: ordena reglas críticas y reproduce las trazas esperadas. R28 y R1 usan prioridad 20; R27 usa 15 y se antepone a R26 (10).
* `NOT(HechoSimbolico(codigo=<conclusión>))`: impide que una regla se reactive cuando su conclusión ya está en memoria.

La guarda es necesaria porque una misma premisa puede existir como marco y como proposición simultáneamente.

## 7. Explicabilidad

`explicacion.instrumentar(MotorCompleto)` envuelve las funciones decoradas con `@Rule` sin modificar los módulos. Cuando una regla se dispara:

1. ejecuta la acción original;
2. captura su mensaje técnico;
3. imprime/registra una explicación legible;
4. marca R27 y R28 como alertas;
5. acumula la traza para el resumen final.

La explicación es estática: el catálogo se mantiene manualmente en paralelo a las reglas.

## 8. Interfaces

### Consola

`implementacion/interfaz.py` ofrece menú, ejecución directa por `--caso N` y carga interactiva mediante preguntas. Es la interfaz documentada en el informe final.

### Streamlit

`frontend/app.py` expone los casos formales y un formulario personalizado. Ejecuta el motor real y consume `ESTADO.traza`; no reproduce decisiones con condicionales propios.

## 9. Límites arquitectónicos actuales

* No hay persistencia de inventario ni histórico de ventas.
* No hay conciliación entre comandas y stock físico.
* Las acciones deducidas son principalmente proposiciones simbólicas, no instancias completas de un marco de decisión.
* Las clases de marcos documentan ranuras pero no validan valores con `Field`.
* R26/R27 puede producir un conflicto conceptual en escenarios mixtos; ver `docs/06`.
