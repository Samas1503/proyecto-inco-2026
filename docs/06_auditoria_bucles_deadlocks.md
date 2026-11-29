# 06 – Auditoría de Bucles, Deadlocks y Conflictos

## 1. Alcance

Esta auditoría cubre el diseño formal de R1–R30 y la implementación unificada en `MotorCompleto`. La validación empírica actual está automatizada en `backend/tests/test_casos.py`.

## 2. Grafo proposicional

El grafo dirigido premisa → conclusión contiene 66 nodos y 45 aristas formales. Su ordenamiento topológico es completo y no presenta ciclos.

Consecuencia: ninguna conclusión vuelve a ser premisa de la regla que la generó en la formalización, por lo que no existe una cadena proposicional circular.

## 3. Guardas contra disparos repetidos

Cada regla incorpora una condición del tipo:

```python
NOT(HechoSimbolico(codigo="<conclusion>"))
```

Motivo: una premisa puede existir simultáneamente como marco y como proposición. Sin guarda, la misma regla puede activarse dos veces con la misma evidencia semántica.

La prueba `test_no_hay_disparos_duplicados` verifica que ningún número de regla aparezca repetido en la traza de los tres casos formales.

## 4. Resolución de conflictos por prioridad

El sistema usa `salience` para hacer determinista el orden de disparo:

* R1 = 20 por abastecimiento general de fin de semana/domingo;
* R28 = 20 por seguridad alimentaria;
* R27 = 15, por encima de R26 = 10;
* las reglas del módulo A/B usan prioridades descendentes para reproducir la resolución de subíndice mínimo documentada;
* R23 usa prioridad 9 para encadenarse después de R22.

Esto reproduce las trazas esperadas, pero no constituye por sí solo una solución semántica a todos los conflictos. Existen empates de prioridad entre reglas de módulos distintos (por ejemplo R1/R28 en 20 y R6/R27 en 15); en escenarios combinados el orden entre empates puede variar sin alterar el conjunto final de conclusiones.

## 5. Deadlock corregido en la cadena de la carne

Diseño problemático original:

```text
R22: AU → AV
R23: AW → AX
```

Si solo se observa `AU`, R23 nunca puede activarse porque nadie introduce `AW`.

Corrección implementada:

```text
R22: AU → AV ∧ AW
R23: AW → AX
```

La prueba `test_cadena_conservacion_carne_no_queda_en_deadlock` valida el orden `R22 → R23` y la presencia de `AV`, `AW`, `AX`.

## 6. Conflicto abierto entre R26 y R27

Reglas:

```text
R26: BC ∧ BD → BE   (mandar empleado a comprar)
R27: BC ∧ BF ∧ BG → BH   (dar de baja producto)
```

Si un escenario contiene simultáneamente:

```text
BC + BD + BF + BG
```

ambas reglas son lógicamente aplicables. La prioridad hace que R27 se dispare antes, pero no inhibe R26. Por tanto el sistema puede recomendar a la vez:

* comprar de urgencia;
* dar de baja el producto.

Esta contradicción operativa quedó reconocida como limitación en el informe final. Posibles correcciones futuras:

1. agregar `NOT(HechoSimbolico(codigo="BH"))` a R26;
2. agregar una condición negativa sobre carnicerías cerradas a R26;
3. modelar disponibilidad por insumo en lugar de disponibilidad global;
4. educcionar una regla de preferencia explícita con la experta.

No se modificó la semántica en esta integración porque el informe final la conserva como trabajo pendiente.

## 7. Tope de seguridad

Las interfaces usan:

```python
motor.run(steps=500)
```

Si una regla futura introduce un bucle, el motor no quedará ejecutando indefinidamente. El tope no sustituye la auditoría formal; es una protección operativa.

## 8. Evidencia empírica actual

`cd backend && python -m unittest discover -s tests` valida (en `test_casos.py`):

| Prueba | Resultado esperado |
|---|---|
| Caso 1 | traza `[5, 6, 10]`, deducciones `N,O,P,X` |
| Caso 2 | traza `[7, 8, 9]`, deducciones `T,U,V` |
| Caso 3 | traza `[1, 27]`, deducciones `C,D,BH`, sin R26 |
| Cadena carne | traza inicial `[22, 23]`, deducciones `AV,AW,AX` |
| Duplicados | sin reglas repetidas en casos formales |
| Cobertura | cada regla R1–R30 se activa con sus premisas mínimas |

## 9. Riesgos no cubiertos por la auditoría proposicional

La acyclicidad del grafo no implica corrección operativa completa. Persisten riesgos semánticos:

* identidad de entidades no preservada por `modify`;
* marcos sin validación de ranuras;
* ausencia de cantidades/stock numérico;
* explicaciones estáticas mantenidas manualmente;
* reglas cualitativas que no calculan porcentajes.

Estos puntos deben revisarse antes de escalar el prototipo a un entorno productivo.
