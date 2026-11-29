# 02 – Modelo de Marcos de Conocimiento

## 1. Enfoque

Los marcos de Minsky agrupan atributos del dominio en estructuras semánticas. En Experta se implementan como clases derivadas de `Fact`. En paralelo, `HechoSimbolico` representa proposiciones formales del diccionario `A–BN`.

La implementación es híbrida: las interfaces crean marcos y derivan proposiciones; las reglas aceptan ambos tipos de evidencia.

## 2. Clases implementadas

### `MarcoContexto` / alias `Contexto`

Representa calendario y entorno.

| Ranura | Valores usados | Proposiciones |
|---|---|---|
| `dia` | `lunes`…`domingo`, `fin_de_semana` | A, B |
| `momento` | `manana`, `tarde`, `noche` | compone BF |
| `horario_critico` | `domingo_tarde`, `ninguno` | BF |
| `temperatura` | `frio`, `templado`, `calido` | M |
| `clima` | `soleado`, `nublado`, `lluvioso` | R |
| `es_quincena` | booleano | Q |
| `evento` | `boca_river`, `desfile_23_agosto`, `ninguno` | E, I |
| `competencia` | `alta`, `normal`, `baja` | J |

### `MarcoCliente` / alias `Cliente`

Representa demanda y perfil de comensales.

| Ranura | Valores usados | Proposiciones |
|---|---|---|
| `tipo` | `familia`, `jovenes`, `ejecutivos`, `general` | W, Y |
| `reservas` | `grupos_grandes`, `mesas_chicas`, `ninguna` | S |
| `comportamiento` | `alta_bebida_baja_comida` | T |
| `preferencia` | `menu_al_plato`, `bebidas_y_sandwiches` | X, Z |

`T`, `X` y `Z` normalmente son deducidas por reglas, no cargadas como observaciones iniciales.

### `MarcoInsumo` / alias `Insumo`

Representa productos y estado de inventario.

| Ranura | Valores usados | Proposiciones |
|---|---|---|
| `nombre` | `carne`, `cerveza`, `hielo`, etc. | AA, AJ, AU |
| `categoria` | `perecedero_diario`, `bebidas_generales`, `pizza_y_aderezos` | AC, AO, AS |
| `estado` | `fraccionada_en_folex`, etc. | AW |
| `apariencia_carne` | `normal`, `color_oscuro` | BI |
| `aumento_costo_carne` | booleano | BK |
| `aumento_costo_bebida` | booleano | BM |

### `MarcoProveedor` / alias `Proveedor`

Representa disponibilidad y precios de abastecimiento.

| Ranura | Valores usados | Proposiciones |
|---|---|---|
| `cercanos_abiertos` | booleano | BD |
| `carnicerias_abiertas` | booleano | BG si es `False` |
| `sostiene_precio` | booleano | AL si es `False` |
| `precio_mas_barato` | booleano | AM si es `True` |

### `MarcoOperacion` / alias `Operacion`

Representa tareas, comandas y crisis.

| Ranura | Valores usados | Proposiciones |
|---|---|---|
| `tarea` | `compra_diaria`, `ingreso_mercaderia`, `llegada_mercaderia` | AE, AQ, BA |
| `comanda` | `carne` | AY |
| `duena_disponible` | booleano | AH si es `False` |
| `quiebre_stock_critico` | booleano | BC |

### `HechoSimbolico`

```python
HechoSimbolico(codigo="M", desc="Temperatura es frío", valor=True)
```

Permite activar reglas directamente por código proposicional y preserva la trazabilidad con la formalización.

## 3. Derivación de proposiciones

`con_simbolicos()` (`backend/motor_sbc/carga_interactiva.py`) recorre `DICCIONARIO_PROPOSICIONES` y agrega un `HechoSimbolico` cuando una ranura del marco coincide con el valor canonizado. Por ejemplo:

```python
MarcoContexto(temperatura="frio")
# deriva
HechoSimbolico(codigo="M", desc="Temperatura es frío", valor=True)
```

Esto mantiene sincronizados los dos niveles de representación para los hechos ingresados por la interfaz.

## 4. Relación con acciones

Las proposiciones de acción (`C`, `D`, `N`, `U`, `BE`, `BH`, etc.) no tienen un marco de decisión propio. Las reglas las asieren principalmente como `HechoSimbolico`. Algunas reglas también crean hechos de marco auxiliares, por ejemplo `Insumo(estado="fraccionada_en_folex")` para habilitar R23.

## 5. Limitaciones del modelo actual

1. Las clases de marcos no declaran `Field` ni validación estructural; Experta acepta cualquier clave de ranura.
2. No se preserva identidad de entidad mediante `AS` + `self.modify`: algunas reglas crean nuevos hechos en lugar de modificar el mismo insumo/cliente.
3. No existen ranuras numéricas de stock, cantidad comprada, costo o porcentaje de merma.
4. La correspondencia marco ↔ proposición se aplica a hechos iniciales de interfaz, pero no todas las acciones deducidas generan un marco semántico completo.

Estas limitaciones no impiden ejecutar los casos formales, pero deben considerarse antes de usar el prototipo como sistema de inventario real.
