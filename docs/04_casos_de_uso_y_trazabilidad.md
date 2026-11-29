# 04 – Casos de Uso y Trazabilidad

Los casos formales se validaron con el motor unificado. Los resultados coinciden con el informe final y están automatizados en `implementacion/test_casos.py`.

## Caso 1 – Ajuste de menú por clima frío y público familiar

**Memoria inicial:** `BH0 = {M, W}`

* `M`: temperatura fría;
* `W`: tipo de cliente familia.

| Ciclo | Conflicto | Disparo | Nuevos hechos |
|---|---|---|---|
| 1 | `{R5, R6, R10}` | R5 | `N` |
| 2 | `{R6, R10}` | R6 | `O, P` |
| 3 | `{R10}` | R10 | `X` |

**Resultado esperado:** `N, O, P, X`
**Orden validado:** `R5 → R6 → R10`

Interpretación: sumar sopas/menú caliente, mantener sándwiches y pizzas habituales, y anticipar preferencia por comida al plato.

## Caso 2 – Quincena, sol y grupos grandes

**Memoria inicial:** `BH0 = {Q, R, S}`

* `Q`: quincena/cobro;
* `R`: clima soleado;
* `S`: reservas de grupos grandes.

| Ciclo | Conflicto | Disparo | Nuevos hechos |
|---|---|---|---|
| 1 | `{R7}` | R7 | `T` |
| 2 | `{R8, R9}` | R8 | `U` |
| 3 | `{R9}` | R9 | `V` |

**Resultado esperado:** `T, U, V`
**Orden validado:** `R7 → R8 → R9`

Interpretación: se infiere alta bebida y baja comida elaborada; por tanto se aumentan destilados/snacks y se reducen vegetales.

## Caso 3 – Crisis un domingo por la tarde

**Memoria inicial simbólica:** `BH0 = {BC, BF, BG}`

* `BC`: momento crítico y falta insumo;
* `BF`: domingo por la tarde;
* `BG`: carnicerías cerradas.

| Ciclo | Evaluación | Disparo | Nuevos hechos |
|---|---|---|---|
| 1 | R26 incompleta porque falta `BD`; R1 también aplicable porque el contexto declara domingo | R1 | `C, D` |
| 2 | R27 satisfecha | R27 | `BH` |

**Núcleo esperado del caso:** `BH`
**Resultado real del motor completo:** `C, D, BH`
**Orden validado:** `R1 → R27`

La activación adicional de R1 no contradice el caso: el cargador declara `dia="domingo"`, y el conocimiento de la experta indica que los domingos se compra más para surtir los turnos. R26 no se dispara porque no existe evidencia de negocios cercanos abiertos (`BD`).

## Ejemplo adicional – cadena de conservación de carne

**Memoria inicial:** `{AU}`

| Ciclo | Disparo | Nuevos hechos |
|---|---|---|
| 1 | R22 | `AV, AW` |
| 2 | R23 | `AX` |

**Orden validado:** `R22 → R23`

R22 declara el estado intermedio `AW` (`carne en folex`) para habilitar R23. Esta decisión corrige el deadlock identificado durante la auditoría.

## Prueba negativa incorporada

`test_casos.py` verifica que en los tres casos no haya números de regla repetidos en la traza. Las guardas `NOT` evitan que la coexistencia de marco y proposición active dos veces la misma regla.

## Corrección respecto de la fuente histórica

`documentos_referencia/formalizacion_logica.txt` contiene erratas narrativas en las conclusiones de los Casos 2 y 3. Las trazas correctas son las de este documento, la sección 5 del informe final y las pruebas automatizadas.
