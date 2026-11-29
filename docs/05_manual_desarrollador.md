# 05 – Manual de Desarrollo y Ejecución

## 1. Requisitos

* Python 3.8 o superior; el informe final fue probado en Python 3.12.
* `experta==1.9.4`.
* `frozendict==1.2` exactamente.
* `streamlit>=1.28.0` solo para la interfaz web.

Instalación completa:

```bash
pip install -r frontend/requirements.txt
```

Instalación mínima de consola:

```bash
pip install frozendict==1.2 experta==1.9.4
```

No usar `frozendict>=2.x`: Experta 1.9.4 declara la dependencia exacta `frozendict==1.2` y no es compatible con la línea 2.x.

## 2. Parche de compatibilidad Python 3.10+

`experta` depende de nombres retirados de `collections` en Python 3.10+. `marcos.py` aplica el parche antes de importar Experta. Por eso el orden correcto es:

```python
import marcos
import experta  # o módulos que lo importen indirectamente
```

Las interfaces y el motor ya importan `marcos.py` primero.

## 3. Ejecución por consola

```bash
cd implementacion
python interfaz.py
```

Opciones del menú:

| Opción | Acción |
|---|---|
| 1 | Ejecutar Caso 1: clima frío y público familiar. |
| 2 | Ejecutar Caso 2: quincena, sol y grupos grandes. |
| 3 | Ejecutar Caso 3: crisis de abastecimiento un domingo por la tarde. |
| 4 | Ingresar hechos del día mediante preguntas. |
| 5 | Activar/desactivar detalle técnico. |
| 0 | Salir. |

Ejecución directa:

```bash
python interfaz.py --caso 1
python interfaz.py --caso 2
python interfaz.py --caso 3
python interfaz.py --caso 1 --detalle
```

## 4. Ejecución web

```bash
streamlit run frontend/app.py
```

La interfaz web permite:

* ejecutar los casos formales;
* cargar un escenario personalizado;
* ver reglas disparadas con premisa y forma lógica;
* identificar alertas R27/R28;
* exportar la traza en JSON;
* inspeccionar la salida técnica capturada del motor.

## 5. Pruebas

```bash
cd implementacion
python test_casos.py
```

Salida esperada: seis pruebas `OK`.

Las pruebas usan redirección de `stdout` para no depender del texto impreso y validan la traza estructurada (`ESTADO.traza`) más la memoria simbólica final.

## 6. Uso programático correcto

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

Detalles importantes:

* `cargar_caso_N()` devuelve una lista de hechos; no la declara automáticamente.
* `reiniciar()` limpia la traza de explicación.
* `steps=500` es un tope de seguridad para detectar bucles en reglas futuras.

## 7. Ejecución en Google Colab

1. Subir los seis módulos `.py` a una carpeta de Drive o al entorno de Colab.
2. Ejecutar la primera celda del cuaderno principal para instalar dependencias y aplicar compatibilidad.
3. Verificar que estén presentes:
   * `marcos.py`;
   * `reglas_modulos_a_b.py`;
   * `reglas_modulos_c_d_e.py`;
   * `explicacion.py`;
   * `motor_completo.py`;
   * `interfaz.py`.
4. Ejecutar:

```python
import interfaz
interfaz.menu()
```

Si se modifica un `.py` en Drive, reiniciar el entorno de ejecución para evitar módulos cacheados.

## 8. Mantenimiento: agregar una regla

1. Agregar la proposición a `DICCIONARIO_PROPOSICIONES` en `marcos.py`.
2. Implementar la regla en el módulo correspondiente con nombre `rNN_descripcion`.
3. Aceptar marco y proposición cuando corresponda.
4. Agregar guarda `NOT` sobre la conclusión.
5. Definir `salience` solo si altera deliberadamente la resolución de conflictos.
6. Registrar la explicación:

```python
from explicacion import registrar_explicacion
registrar_explicacion(
    31,
    premisa="...",
    conclusion="...",
    formal="...",
    deduce=("XX",),
)
```

7. Agregar una prueba en `test_casos.py`.

## 9. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `AttributeError: module 'collections' has no attribute 'Mapping'` | Experta importada antes del parche | Importar `marcos.py` primero. |
| Conflicto de dependencias con `frozendict` | Instalada línea 2.x | `pip install frozendict==1.2 experta==1.9.4`. |
| `FileNotFoundError` o aviso de módulo ausente | Falta uno de los seis `.py` | Copiar todos los módulos en la misma carpeta. |
| “AVISO: no se encontró reglas_modulos_a_b.py” | Motor degradado | Copiar `reglas_modulos_a_b.py`; sin él no hay motor completo. |
| Tope de 500 disparos alcanzado | Posible bucle | Revisar guardas `NOT` y conclusiones repetidas. |
| Cambios en Colab no se reflejan | Módulos cacheados | Reiniciar entorno de ejecución. |

## 10. Fallback sin Experta

`marcos.py` incluye clases compatibles mínimas para inspección estructural cuando Experta no está instalada. Ese fallback **no debe interpretarse como validación inferencial**. Para validar el sistema usar siempre las dependencias reales y `test_casos.py`.
