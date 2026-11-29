# Implementación del Trabajo de Campo – InCo 2026

Este directorio contiene el motor completo del Sistema Basado en Conocimiento y los cuadernos de trabajo.

## Archivos

| Archivo | Responsabilidad |
|---|---|
| `marcos.py` | Diccionario de 66 proposiciones, marcos de Minsky, aliases de hechos, cargadores de los tres casos y parche de compatibilidad de Experta en Python 3.10+. |
| `reglas_modulos_a_b.py` | Reglas R1–R18: demanda/menú y compras/proveedores. Define `MotorModulosAB`. |
| `reglas_modulos_c_d_e.py` | Reglas R19–R30: almacenamiento, crisis, mermas y precios. Define `MotorModulosCDE`. |
| `motor_completo.py` | Une los módulos por herencia múltiple en `MotorCompleto` e instrumenta sus reglas. |
| `explicacion.py` | Catálogo de justificaciones, captura de traza, alertas R27/R28 y resumen de decisiones. |
| `interfaz.py` | Interfaz de consola: casos formales, carga interactiva y detalle técnico. |
| `test_casos.py` | Pruebas automatizadas de trazabilidad, deadlock, duplicación y cobertura de R1–R30. |
| `IC2026 - Trabajo de Campo - G2.ipynb` | Cuaderno principal actualizado con desarrollo, integración y pruebas. |
| `main.ipynb` | Alias actualizado del cuaderno principal. |
| `Punto2_Arquitecto_Base_Hechos.ipynb` | Snapshot histórico del desarrollo del Punto 2; el cuaderno vigente es el principal. |

## Ejecución de consola

```bash
pip install frozendict==1.2 experta==1.9.4
cd implementacion
python interfaz.py
python interfaz.py --caso 1
python interfaz.py --caso 2
python interfaz.py --caso 3
python interfaz.py --caso 1 --detalle
```

El menú permite:

1. ejecutar el Caso 1 (`M,W`);
2. ejecutar el Caso 2 (`Q,R,S`);
3. ejecutar el Caso 3 (`BC,BF,BG`);
4. responder preguntas del día y cargar un escenario combinado;
5. activar/desactivar el detalle técnico.

## Pruebas

```bash
cd implementacion
python test_casos.py
```

Resultado esperado: 6 pruebas en estado `OK`.

## Uso programático

```python
from marcos import cargar_caso_1
from motor_completo import MotorCompleto
from explicacion import reiniciar, resumen

motor = MotorCompleto()
motor.reset()
reiniciar()
for hecho in cargar_caso_1():
    motor.declare(hecho)
motor.run(steps=500)
resumen()
```

Importante: `cargar_caso_N()` **devuelve** la lista de hechos iniciales; no los declara por sí mismo.

## Compatibilidad

* Python 3.8+; probado en Python 3.12.
* `experta==1.9.4` requiere `frozendict==1.2`.
* En Python 3.10+ debe importarse `marcos.py` antes que Experta para aplicar el parche de `collections.Mapping`.

## Nota de diseño

Las reglas aceptan simultáneamente hechos de marco y hechos simbólicos. Por ejemplo, R5 puede activarse por `Contexto(temperatura="frio")` o por `HechoSimbolico(codigo="M")`. Cada regla usa una guarda `NOT` sobre su conclusión para evitar dobles disparos cuando ambas representaciones están presentes.
