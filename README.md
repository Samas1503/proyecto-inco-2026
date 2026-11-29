# 🧠 Sistema Basado en Conocimiento: Optimización de Inventarios en Gastronomía
### Trabajo de Campo – Inteligencia del Conocimiento (InCo 2026)
**Facultad de Ingeniería – Universidad Nacional de Jujuy (FI-UNJu)**

[![Python 3.8+](https://img.shields.io/badge/python-3.8%20%7C%203.10%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Experta](https://img.shields.io/badge/engine-Experta%201.9.4%20(Rete)-orange.svg)](https://github.com/nilp0inter/experta)
[![Streamlit](https://img.shields.io/badge/frontend-Streamlit-red.svg)](https://streamlit.io/)
[![Google Colab](https://img.shields.io/badge/Colab-Open%20Notebook-yellow.svg)](https://colab.research.google.com/github/Samas1503/proyecto-inco-2026/blob/main/implementacion/IC2026%20-%20Trabajo%20de%20Campo%20-%20G2.ipynb)

---

## 👥 Grupo 02 – Integrantes
* **Carrizo, Shaira Maite** (DNI: 44326364) – `44326364@fi.unju.edu.ar`
* **Guari, Benjamin Gabriel** (DNI: 45108543) – `45108543@fi.unju.edu.ar`
* **Ortega, Franco Gabriel** (DNI: 45559826) – `45559826@fi.unju.edu.ar`
* **Paredes, Samuel Elias** (DNI: 44706400) – `44706400@fi.unju.edu.ar`
* **Pellisco, Dana Aylén** (DNI: 43698710) – `pelliscodana.12@gmail.com`
* **Perez Apumaita, Jonatan M. M.** (DNI: 44754394) – `44754394@fi.unju.edu.ar`

---

## 📌 Resumen del dominio y del sistema

En un restaurante, decidir compras y stock no es solo un cálculo de entradas y salidas. Un faltante crítico interrumpe el servicio; un exceso de perecederos genera mermas. Este **Sistema Basado en Conocimiento (SBC)** implementa las heurísticas educcionadas de la encargada gastronómica para asistir decisiones operativas del día.

El sistema está implementado y verificado con:

* **encadenamiento hacia adelante** sobre el motor **Experta** (red Rete);
* representación híbrida con **marcos de Minsky** y **66 proposiciones simbólicas** `A–BN`;
* **30 reglas de producción** distribuidas en cinco módulos:
  * **A:** predicción de demanda y menú, R1–R11;
  * **B:** compras y proveedores, R12–R18;
  * **C:** almacenamiento y conservación, R19–R25;
  * **D:** crisis operativas, R26–R27;
  * **E:** mermas y ajuste de precios, R28–R30;
* **guardas `NOT`** contra disparos repetidos y prioridades (`salience`) para resolución de conflictos;
* **módulo de explicación** que registra premisa, conclusión, forma lógica y proposiciones deducidas;
* interfaces de consola y Streamlit conectadas al motor real.

---

## 🚀 Ejecución rápida

### Instalación local

```bash
git clone https://github.com/Samas1503/proyecto-inco-2026.git
cd proyecto-inco-2026
pip install -r frontend/requirements.txt
```

`frontend/requirements.txt` fija `frozendict==1.2` porque `experta==1.9.4` depende exactamente de esa versión. En Python 3.10 o superior, importar `marcos.py` antes que `experta` aplica el parche de compatibilidad de `collections`.

### Interfaz de consola

```bash
cd implementacion
python interfaz.py                    # menú interactivo
python interfaz.py --caso 1           # caso formal 1
python interfaz.py --caso 2           # caso formal 2
python interfaz.py --caso 3           # caso formal 3
python interfaz.py --caso 1 --detalle # incluye mensajes técnicos de reglas
```

### Interfaz web Streamlit

```bash
streamlit run frontend/app.py
```

La aplicación permite ejecutar los tres casos formales o construir un escenario personalizado. No simula respuestas: instancia `MotorCompleto`, declara la memoria inicial y ejecuta el encadenamiento real.

### Pruebas automatizadas

```bash
cd implementacion
python test_casos.py
```

La suite valida:

* Caso 1: `M,W → N,O,P,X` con orden `R5,R6,R10`;
* Caso 2: `Q,R,S → T,U,V` con orden `R7,R8,R9`;
* Caso 3: `BC,BF,BG → BH`, con la deducción adicional `C,D` por R1 porque el contexto es domingo;
* la cadena de conservación `AU → AV,AW → AX` sin deadlock;
* ausencia de disparos duplicados en los casos formales;
* cobertura mínima de activación de las 30 reglas R1–R30.

### Google Colab

Abrir el cuaderno unificado:
👉 [`IC2026 - Trabajo de Campo - G2.ipynb`](https://colab.research.google.com/github/Samas1503/proyecto-inco-2026/blob/main/implementacion/IC2026%20-%20Trabajo%20de%20Campo%20-%20G2.ipynb)

---

## 📂 Estructura del repositorio

```text
├── README.md
├── GLOSARY.md                                 # Conceptos y diccionario canónico A–BN
│
├── docs/                                      # Documentación técnica
│   ├── 01_arquitectura_del_sistema.md
│   ├── 02_modelo_de_marcos.md
│   ├── 03_base_de_reglas.md
│   ├── 04_casos_de_uso_y_trazabilidad.md
│   ├── 05_manual_desarrollador.md
│   ├── 06_auditoria_bucles_deadlocks.md
│   └── 07_integracion_y_estado_final.md
│
├── implementacion/
│   ├── marcos.py                              # Marcos, diccionario y cargadores de casos
│   ├── reglas_modulos_a_b.py                  # R1–R18 (MotorModulosAB)
│   ├── reglas_modulos_c_d_e.py                # R19–R30 (MotorModulosCDE)
│   ├── motor_completo.py                      # MotorCompleto unificado e instrumentado
│   ├── explicacion.py                         # Catálogo y traza de explicaciones
│   ├── interfaz.py                            # Interfaz de consola
│   ├── test_casos.py                          # Validación reproducible
│   ├── IC2026 - Trabajo de Campo - G2.ipynb   # Cuaderno principal unificado
│   ├── main.ipynb                             # Alias del cuaderno principal
│   └── Punto2_Arquitecto_Base_Hechos.ipynb    # Snapshot histórico del Punto 2
│
├── frontend/
│   ├── app.py                                 # Streamlit conectado al motor real
│   ├── requirements.txt                       # streamlit + experta + frozendict==1.2
│   └── README.md
│
├── specs/                                     # Especificaciones originales por rol
└── documentos_referencia/                     # Fuentes de educción, análisis e informe
```

---

## 📚 Documentación técnica

* 📖 [`GLOSARY.md`](GLOSARY.md): glosario y diccionario de las 66 proposiciones.
* 🏛️ [`docs/01_arquitectura_del_sistema.md`](docs/01_arquitectura_del_sistema.md): arquitectura e integración de módulos.
* 🧱 [`docs/02_modelo_de_marcos.md`](docs/02_modelo_de_marcos.md): marcos, ranuras y representación híbrida.
* 📋 [`docs/03_base_de_reglas.md`](docs/03_base_de_reglas.md): catálogo formal de R1–R30.
* 📊 [`docs/04_casos_de_uso_y_trazabilidad.md`](docs/04_casos_de_uso_y_trazabilidad.md): trazas formales y resultados reales.
* 💻 [`docs/05_manual_desarrollador.md`](docs/05_manual_desarrollador.md): instalación, ejecución y mantenimiento.
* 🛡️ [`docs/06_auditoria_bucles_deadlocks.md`](docs/06_auditoria_bucles_deadlocks.md): control de bucles, conflictos y límites.
* 🧾 [`docs/07_integracion_y_estado_final.md`](docs/07_integracion_y_estado_final.md): integración del material del Drive, validación y limitaciones.

---

## ⚠️ Limitaciones conocidas del conocimiento actual

El informe final reconoce explícitamente estas limitaciones; no son errores de instalación ni de ejecución:

1. Las reglas son cualitativas: recomiendan aumentar/reducir, pero no calculan cantidades ni porcentajes.
2. Si coexisten negocios cercanos abiertos y carnicerías cerradas, **R26 y R27 pueden dispararse juntas** con recomendaciones opuestas; actualmente solo se ordenan por prioridad.
3. R27 está muy ligada al caso “domingo por la tarde” y requiere una tercera educción para generalizarse.
4. El sistema no mantiene stock numérico ni concilia comandas con existencias reales.
5. La explicación es estática: usa un catálogo mantenido manualmente y no responde preguntas contrafactuales del tipo “¿por qué no?”.
6. Las clases de marcos no validan todavía tipos ni valores de ranuras; la validación opera sobre los valores cargados por las interfaces.

---

## 📚 Referencias

1. Blancas, Mitchell: *Sistema experto y sistema basado en conocimiento – Parte 2 (Python con Experta)*.
2. Martínez Santiago, Fernando: *Tutorial de CLIPS (I)*, Universidad de Jaén.
3. Minsky, Marvin (1974): *A Framework for Representing Knowledge*.
4. Material de la cátedra InCo 2026, FI-UNJu.
