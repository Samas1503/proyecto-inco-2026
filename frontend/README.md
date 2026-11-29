# Frontend Streamlit – SBC Gastronómico

Interfaz web del sistema experto, conectada al motor real implementado en `implementacion/`.

## Ejecutar

```bash
pip install -r frontend/requirements.txt
streamlit run frontend/app.py
```

Abrir `http://localhost:8501` si el navegador no se abre automáticamente.

## Funciones

* ejecutar los tres casos formales con un clic;
* construir un escenario personalizado por contexto, clientes, operación, proveedores e insumos;
* mostrar memoria inicial simbólica, reglas disparadas, premisas, conclusiones y forma lógica;
* destacar como alertas las reglas críticas R27 y R28;
* exportar la traza de inferencia en JSON;
* mostrar la salida técnica capturada del motor.

## Detalle técnico

`app.py` no contiene respuestas hardcodeadas. En cada ejecución:

1. importa `implementacion/`;
2. instancia `MotorCompleto`;
3. reinicia la traza del módulo de explicación;
4. declara los hechos iniciales;
5. ejecuta `motor.run(steps=500)`;
6. lee `ESTADO.traza` y la memoria de trabajo resultante.

## Dependencias

```text
streamlit>=1.28.0
frozendict==1.2
experta==1.9.4
```

La versión exacta de `frozendict` es necesaria porque Experta 1.9.4 no es compatible con la línea 2.x.
