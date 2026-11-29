# 📚 Documentación del SBC – Índice maestro
### Optimización de Inventarios en Gastronomía · InCo 2026 · Grupo 02 · FI-UNJu

Este directorio reúne toda la documentación del proyecto: los documentos
técnicos numerados (01–13), el material de presentación/defensa, el glosario,
las especificaciones históricas de roles y las fuentes de referencia
(educción, formalización e informe final).

Para una guía rápida de instalación y uso, ver el
[`README.md`](../README.md) de la raíz del repositorio.

---

## 🗂️ Documentos técnicos (01–13)

| Doc | Título | Contenido |
|---|---|---|
| [`01_arquitectura_del_sistema.md`](01_arquitectura_del_sistema.md) | Arquitectura del sistema | Decisión de encadenamiento hacia adelante, representación híbrida marcos + proposiciones, diagrama de componentes, ciclo de ejecución, resolución de conflictos y canales de acceso. |
| [`02_modelo_de_marcos.md`](02_modelo_de_marcos.md) | Modelo de marcos | Las 5 clases de marcos (`MarcoContexto`, `MarcoCliente`, `MarcoInsumo`, `MarcoProveedor`, `MarcoOperacion`), `HechoSimbolico`, derivación marco → proposición y limitaciones del modelo. |
| [`03_base_de_reglas.md`](03_base_de_reglas.md) | Base de reglas | Catálogo formal de las 30 reglas R1–R30 por módulo (A: demanda, B: compras, C: almacenamiento, D: crisis, E: mermas), guardas `NOT` y prioridades `salience`. |
| [`04_casos_de_uso_y_trazabilidad.md`](04_casos_de_uso_y_trazabilidad.md) | Casos de uso y trazabilidad | Los 3 casos formales con traza ciclo a ciclo, la cadena de conservación de la carne y la corrección de erratas de la fuente histórica. |
| [`05_manual_desarrollador.md`](05_manual_desarrollador.md) | Manual de desarrollo | Requisitos, instalación (`pip install -e ./backend`), ejecución por CLI/REPL/API/web local, pruebas (113), uso programático, Colab y guía para agregar reglas. |
| [`06_auditoria_bucles_deadlocks.md`](06_auditoria_bucles_deadlocks.md) | Auditoría de bucles y deadlocks | Grafo proposicional, anti-duplicación, `salience`, deadlock corregido en R22/R23, conflicto abierto R26/R27 y tope de 500 disparos. |
| [`07_integracion_y_estado_final.md`](07_integracion_y_estado_final.md) | Integración y estado final | Historial de hitos (integración del Drive, reorganización en paquete `motor-sbc`, evolución posterior), resultados de validación, limitaciones reconocidas y trabajo futuro. |
| [`08_manual_del_agente.md`](08_manual_del_agente.md) | Manual del agente | Cómo usar el backend como agente de consola: CLI one-shot `sbc`, REPL `sbc>`, API REST y uso como librería Python con `AgenteSBC`. |
| [`09_grafos_de_inferencia.md`](09_grafos_de_inferencia.md) | Grafos de inferencia | Grafo de inferencias vs. grafo de decisiones, tipos de nodos y aristas, replay ciclo a ciclo (`hasta_ciclo`), exportación DOT/PNG y limitaciones de las reglas con `OR`. |
| [`10_despliegue_vercel_neon.md`](10_despliegue_vercel_neon.md) | Despliegue | Guía del deploy serverless: backend FastAPI en Vercel + Neon Postgres + frontend Vite en Vercel, verificación y troubleshooting. |
| [`11_lenguaje_natural_y_aprendizaje.md`](11_lenguaje_natural_y_aprendizaje.md) | Lenguaje natural y aprendizaje | Parser NL determinista (frases, negación, implicaciones), ciclo de feedback y certeza empírica Laplace, preguntas del motor — con ejemplos reales. |
| [`12_reglas_custom_y_validacion.md`](12_reglas_custom_y_validacion.md) | Reglas custom y validación | Constructor interactivo, tablas de exclusiones/oposiciones, análisis estático, simulación de impacto (490 escenarios), veredictos y ejecución post-cadena. |
| [`13_api_rest.md`](13_api_rest.md) | Referencia de la API REST | Todos los endpoints con ejemplos curl request/response reales: inferencia, conocimiento, historial/estadísticas/feedback y reglas custom. |
| [`PRESENTACION.md`](PRESENTACION.md) | Material de defensa | Narrativa de presentación, demo script paso a paso, datos técnicos clave, FAQ anticipado de docentes y glosario mínimo. |
| [`GLOSARY.md`](GLOSARY.md) | Glosario | Conceptos de ingeniería del conocimiento y del dominio gastronómico, diccionario canónico de las 66 proposiciones (A–BN), estructura de marcos y términos de implementación. |

---

## 📋 `especificaciones/` — guías históricas por rol

Especificaciones individuales con las que se organizó el trabajo del grupo
(asignación de puntos, metodología y criterios de aceptación). La integración
ya fue completada: se conservan como referencia histórica.

| Archivo | Rol |
|---|---|
| [`especificaciones/README.md`](especificaciones/README.md) | Guía maestra: pilares metodológicos, protocolo Grill-With-Me y mapa de roles. |
| [`especificaciones/01_coordinador_estudio_evaluativo.md`](especificaciones/01_coordinador_estudio_evaluativo.md) | Coordinador: estudio evaluativo de herramientas (Experta vs CLIPS/DROOLS/Prolog) e informe final. |
| [`especificaciones/03_ingeniero_reglas_modulos_a_b.md`](especificaciones/03_ingeniero_reglas_modulos_a_b.md) | Ingeniero de reglas 1: R1–R18 (demanda, menú, compras y proveedores). |
| [`especificaciones/04_ingeniero_reglas_modulos_c_d_e.md`](especificaciones/04_ingeniero_reglas_modulos_c_d_e.md) | Ingeniero de reglas 2: R19–R30 (almacenamiento, crisis y mermas). |
| [`especificaciones/05_desarrollador_frontend_explicacion.md`](especificaciones/05_desarrollador_frontend_explicacion.md) | Desarrollador de frontend y módulo de explicación. |
| [`especificaciones/06_qa_validador_casos.md`](especificaciones/06_qa_validador_casos.md) | QA: validación de los casos formales, salience y ciclos. |

---

## 📄 `referencia/` — fuentes y procedencia

Fuentes originales del trabajo de campo y material incorporado desde el
Drive del grupo. Ver [`referencia/README.md`](referencia/README.md) para el
detalle de cada archivo y las observaciones de consistencia (la formalización
histórica tiene erratas corregidas en los docs 03 y 04).

| Archivo | Contenido |
|---|---|
| `entrevista_inventario.txt` | Primera entrevista a la experta. |
| `planificacion_preguntas.txt` | Preparación de la educción. |
| `definicion_de_dominio.txt` | Delimitación inicial del problema. |
| `formalizacion_logica.txt` | Formalización original (fuente histórica con erratas). |
| `clips_tutorial_ujaen.txt` | Tutorial de CLIPS (U. de Jaén), base metodológica. |
| `division_de_puntos.txt` | Distribución de roles del grupo. |
| `analisis_educcion_y_tarea.txt` + `.docx` | Segunda educción y análisis de tarea. |
| `informe_trabajo_de_campo_extraido.txt` + `.docx` | Informe final del trabajo de campo. |

## 📓 `notebooks/` — cuadernos históricos

Los cuadernos de Colab del desarrollo original (`IC2026 - Trabajo de Campo -
G2.ipynb`, `main.ipynb`, `Punto2_Arquitecto_Base_Hechos.ipynb`) se conservan
como evidencia académica en [`notebooks/`](notebooks/). La fuente de verdad
del código es el paquete `backend/motor_sbc`.

---

## 🧭 ¿Por dónde empezar?

* **Quiero ejecutar el sistema** → [`README.md`](../README.md) raíz + [doc 05](05_manual_desarrollador.md).
* **Quiero usarlo como agente de consola / API / librería** → [doc 08](08_manual_del_agente.md) + [doc 13](13_api_rest.md).
* **Quiero entender la arquitectura y el modelo de conocimiento** → [doc 01](01_arquitectura_del_sistema.md) + [doc 02](02_modelo_de_marcos.md).
* **Quiero auditar reglas, trazas y conflictos** → [doc 03](03_base_de_reglas.md) + [doc 04](04_casos_de_uso_y_trazabilidad.md) + [doc 06](06_auditoria_bucles_deadlocks.md).
* **Quiero visualizar la inferencia** → [doc 09](09_grafos_de_inferencia.md).
* **Quiero entender el lenguaje natural, el feedback y las preguntas** → [doc 11](11_lenguaje_natural_y_aprendizaje.md).
* **Quiero crear/validar reglas nuevas** → [doc 12](12_reglas_custom_y_validacion.md).
* **Quiero desplegar a producción** → [doc 10](10_despliegue_vercel_neon.md).
* **Voy a defender el proyecto** → [PRESENTACION.md](PRESENTACION.md).
* **Busco el significado de una proposición (A–BN) o un término** → [GLOSARY.md](GLOSARY.md).
* **Busco las fuentes de educción o el informe final** → [`referencia/`](referencia/README.md).
