/**
 * Respuestas mock del contrato de API para desarrollar sin backend.
 * Se activan con VITE_USE_MOCKS=true (ver api.ts). Los datos reproducen el
 * comportamiento real del motor: caso frío+familia (R5,R6,R10), quincena+sol
 * con pregunta sugerida sobre R7, y crisis de domingo (R1 + alerta R27).
 */

import type {
  Contradiccion,
  Estadisticas,
  FeedbackRequest,
  FeedbackResponse,
  Historial,
  ImpactoRegla,
  PasoTraza,
  Proposiciones,
  ReglaCreada,
  ReglaCustom,
  ReglaInfo,
  ReglaNueva,
  ReglasCustom,
  ResultadoConsulta,
  Salud,
  Solapamiento,
  ValidacionRegla,
} from "./types";
import { etiquetaRegla } from "./domain";

const SALUD: Salud = { estado: "ok", motor: "MotorCompleto", reglas: 30, version: "1.0.0" };

const CERTEZAS: Record<string, { disparos: number; aplicadas: number; exitos: number; fracasos: number; certeza: number | null }> = {
  "1": { disparos: 9, aplicadas: 4, exitos: 3, fracasos: 1, certeza: 0.67 },
  "5": { disparos: 12, aplicadas: 6, exitos: 5, fracasos: 1, certeza: 0.75 },
  "6": { disparos: 12, aplicadas: 5, exitos: 4, fracasos: 1, certeza: 0.71 },
  "7": { disparos: 7, aplicadas: 4, exitos: 3, fracasos: 1, certeza: 0.67 },
  "10": { disparos: 11, aplicadas: 7, exitos: 6, fracasos: 1, certeza: 0.78 },
  "26": { disparos: 4, aplicadas: 2, exitos: 2, fracasos: 0, certeza: 0.75 },
  "27": { disparos: 4, aplicadas: 3, exitos: 2, fracasos: 1, certeza: 0.6 },
};

// -------------------------------------------------------------------------
// Consulta A: "hace frío y vienen familias" -> M,W -> R5,R6,R10
// -------------------------------------------------------------------------
const CONSULTA_FRIO_FAMILIA: ResultadoConsulta = {
  iniciales: ["M", "W"],
  no_reconocidos: [],
  memoria: ["M", "W", "N", "O", "P", "X"],
  deducidas: ["N", "O", "P", "X"],
  traza: [
    {
      regla: 5,
      etiqueta: "R_E / R5",
      premisa: "la temperatura es fría (M)",
      conclusion: "Ofrecer menú caliente (sopas) (N)",
      formal: "M → N",
      tipo: "sugerencia",
      deduce: ["N"],
    },
    {
      regla: 6,
      etiqueta: "R_F / R6",
      premisa: "la temperatura es fría (M)",
      conclusion: "Mantener el menú habitual y ofrecer sándwiches y pizzas (O, P)",
      formal: "M → O ∧ P",
      tipo: "sugerencia",
      deduce: ["O", "P"],
    },
    {
      regla: 10,
      etiqueta: "R_J / R10",
      premisa: "el tipo de cliente es Familia (W)",
      conclusion: "Los comensales prefieren menú al plato (X)",
      formal: "W → X",
      tipo: "sugerencia",
      deduce: ["X"],
    },
  ],
  reglas_disparadas: [5, 6, 10],
  alertas: [],
  disparos: 3,
  tope_alcanzado: false,
  parseo: {
    codigos: ["M", "W"],
    reconocidos: [
      { codigo: "M", frase: "hace frio", posicion: 0, implicado: false },
      { codigo: "W", frase: "vienen familias", posicion: 3, implicado: false },
    ],
    negados: [],
  },
  preguntas_sugeridas: [],
  certezas: CERTEZAS,
  consulta_id: 41,
  grafos: {
    inferencia: {
      nodos: [
        { id: "M", tipo: "inicial", etiqueta: "M: Temperatura es frío", ciclo: 0 },
        { id: "W", tipo: "inicial", etiqueta: "W: Tipo de cliente es Familia", ciclo: 0 },
        { id: "R5", tipo: "regla", etiqueta: "R5", ciclo: 1 },
        { id: "N", tipo: "accion", etiqueta: "N: Ofrecer menú caliente (sopas)", ciclo: 1 },
        { id: "R6", tipo: "regla", etiqueta: "R6", ciclo: 2 },
        { id: "O", tipo: "accion", etiqueta: "O: Mantener menú habitual", ciclo: 2 },
        { id: "P", tipo: "accion", etiqueta: "P: Ofrecer sándwiches y pizzas", ciclo: 2 },
        { id: "R10", tipo: "regla", etiqueta: "R10", ciclo: 3 },
        { id: "X", tipo: "deducida", etiqueta: "X: Preferencia es Menú al plato", ciclo: 3 },
      ],
      aristas: [
        { origen: "M", destino: "R5", tipo: "premisa", ciclo: 1 },
        { origen: "R5", destino: "N", tipo: "conclusion", ciclo: 1 },
        { origen: "M", destino: "R6", tipo: "premisa", ciclo: 2 },
        { origen: "R6", destino: "O", tipo: "conclusion", ciclo: 2 },
        { origen: "R6", destino: "P", tipo: "conclusion", ciclo: 2 },
        { origen: "W", destino: "R10", tipo: "premisa", ciclo: 3 },
        { origen: "R10", destino: "X", tipo: "conclusion", ciclo: 3 },
      ],
    },
    decisiones: {
      nodos: [
        { id: "M", tipo: "inicial", etiqueta: "M: Temperatura es frío", ciclo: 0 },
        { id: "R5", tipo: "regla", etiqueta: "R5", ciclo: 1 },
        { id: "N", tipo: "accion", etiqueta: "N: Ofrecer menú caliente (sopas)", ciclo: 1 },
        { id: "R6", tipo: "regla", etiqueta: "R6", ciclo: 2 },
        { id: "O", tipo: "accion", etiqueta: "O: Mantener menú habitual", ciclo: 2 },
        { id: "P", tipo: "accion", etiqueta: "P: Ofrecer sándwiches y pizzas", ciclo: 2 },
      ],
      aristas: [
        { origen: "M", destino: "R5", tipo: "premisa", ciclo: 1 },
        { origen: "R5", destino: "N", tipo: "conclusion", ciclo: 1 },
        { origen: "M", destino: "R6", tipo: "premisa", ciclo: 2 },
        { origen: "R6", destino: "O", tipo: "conclusion", ciclo: 2 },
        { origen: "R6", destino: "P", tipo: "conclusion", ciclo: 2 },
      ],
    },
  },
};

// -------------------------------------------------------------------------
// Consulta B: "es quincena y hace sol" -> Q,R (sin reglas; pregunta por S)
// -------------------------------------------------------------------------
const CONSULTA_QUINCENA_SOL: ResultadoConsulta = {
  iniciales: ["Q", "R"],
  no_reconocidos: [],
  memoria: ["Q", "R"],
  deducidas: [],
  traza: [],
  reglas_disparadas: [],
  alertas: [],
  disparos: 0,
  tope_alcanzado: false,
  parseo: {
    codigos: ["Q", "R"],
    reconocidos: [
      { codigo: "Q", frase: "es quincena", posicion: 0, implicado: false },
      { codigo: "R", frase: "hace sol", posicion: 3, implicado: false },
    ],
    negados: [],
  },
  preguntas_sugeridas: [
    {
      regla: 7,
      faltante: "S",
      descripcion_faltante: "Reservas son grupos grandes",
      presentes: ["Q", "R"],
      pregunta: "¿Reservas son grupos grandes?",
    },
  ],
  certezas: CERTEZAS,
  consulta_id: 42,
};

// -------------------------------------------------------------------------
// Consulta C: crisis domingo -> BF(+B implicado),BC,BG -> R1 (C,D) + R27 alerta
// -------------------------------------------------------------------------
const CONSULTA_CRISIS: ResultadoConsulta = {
  iniciales: ["BF", "B", "BC", "BG"],
  no_reconocidos: [],
  memoria: ["BF", "B", "BC", "BG", "C", "D", "BH"],
  deducidas: ["C", "D", "BH"],
  traza: [
    {
      regla: 1,
      etiqueta: "R_A / R1",
      premisa: "es fin de semana o domingo (A o B)",
      conclusion: "Aumentar la compra de mercadería (C) y surtir para mañana, tarde y noche (D)",
      formal: "A ∨ B → C ∧ D",
      tipo: "sugerencia",
      deduce: ["C", "D"],
    },
    {
      regla: 27,
      etiqueta: "R_AA / R27",
      premisa:
        "hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG)",
      conclusion: "Dar de baja el producto y ofrecer una alternativa (BH)",
      formal: "BC ∧ BF ∧ BG → BH",
      tipo: "alerta",
      deduce: ["BH"],
    },
  ],
  reglas_disparadas: [1, 27],
  alertas: [
    {
      regla: 27,
      etiqueta: "R_AA / R27",
      premisa:
        "hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG)",
      conclusion: "Dar de baja el producto y ofrecer una alternativa (BH)",
      formal: "BC ∧ BF ∧ BG → BH",
      tipo: "alerta",
      deduce: ["BH"],
    },
  ],
  disparos: 2,
  tope_alcanzado: false,
  parseo: {
    codigos: ["BF", "BC", "BG", "B"],
    reconocidos: [
      { codigo: "BF", frase: "domingo por la tarde", posicion: 1, implicado: false },
      { codigo: "BC", frase: "quiebre de stock", posicion: 6, implicado: false },
      { codigo: "BG", frase: "carnicerias estan cerradas", posicion: 10, implicado: false },
      { codigo: "B", frase: "(implicado por domingo por la tarde)", posicion: 1, implicado: true },
    ],
    negados: [],
  },
  preguntas_sugeridas: [],
  certezas: CERTEZAS,
  consulta_id: 43,
  grafos: {
    inferencia: {
      nodos: [
        { id: "BF", tipo: "inicial", etiqueta: "BF: Día es Domingo por la tarde", ciclo: 0 },
        { id: "B", tipo: "inicial", etiqueta: "B: Día es Domingo", ciclo: 0 },
        { id: "BC", tipo: "inicial", etiqueta: "BC: Momento es Crítico y Falta Insumo", ciclo: 0 },
        { id: "BG", tipo: "inicial", etiqueta: "BG: Carnicerías están cerradas", ciclo: 0 },
        { id: "R1", tipo: "regla", etiqueta: "R1", ciclo: 1 },
        { id: "C", tipo: "accion", etiqueta: "C: Aumentar compra de mercadería", ciclo: 1 },
        { id: "D", tipo: "accion", etiqueta: "D: Surtir para mañana, tarde y noche", ciclo: 1 },
        { id: "R27", tipo: "regla", etiqueta: "R27", ciclo: 2, alerta: true },
        { id: "BH", tipo: "accion", etiqueta: "BH: Dar de baja producto y ofrecer alternativa", ciclo: 2 },
      ],
      aristas: [
        { origen: "B", destino: "R1", tipo: "or", ciclo: 1 },
        { origen: "R1", destino: "C", tipo: "conclusion", ciclo: 1 },
        { origen: "R1", destino: "D", tipo: "conclusion", ciclo: 1 },
        { origen: "BC", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "BF", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "BG", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "R27", destino: "BH", tipo: "conclusion", ciclo: 2 },
      ],
    },
    decisiones: {
      nodos: [
        { id: "BF", tipo: "inicial", etiqueta: "BF: Día es Domingo por la tarde", ciclo: 0 },
        { id: "B", tipo: "inicial", etiqueta: "B: Día es Domingo", ciclo: 0 },
        { id: "BC", tipo: "inicial", etiqueta: "BC: Momento es Crítico y Falta Insumo", ciclo: 0 },
        { id: "BG", tipo: "inicial", etiqueta: "BG: Carnicerías están cerradas", ciclo: 0 },
        { id: "R1", tipo: "regla", etiqueta: "R1", ciclo: 1 },
        { id: "C", tipo: "accion", etiqueta: "C: Aumentar compra de mercadería", ciclo: 1 },
        { id: "D", tipo: "accion", etiqueta: "D: Surtir para mañana, tarde y noche", ciclo: 1 },
        { id: "R27", tipo: "regla", etiqueta: "R27", ciclo: 2, alerta: true },
        { id: "BH", tipo: "accion", etiqueta: "BH: Dar de baja producto y ofrecer alternativa", ciclo: 2 },
      ],
      aristas: [
        { origen: "B", destino: "R1", tipo: "or", ciclo: 1 },
        { origen: "R1", destino: "C", tipo: "conclusion", ciclo: 1 },
        { origen: "R1", destino: "D", tipo: "conclusion", ciclo: 1 },
        { origen: "BC", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "BF", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "BG", destino: "R27", tipo: "premisa", ciclo: 2 },
        { origen: "R27", destino: "BH", tipo: "conclusion", ciclo: 2 },
      ],
    },
  },
};

// -------------------------------------------------------------------------
// Catálogo de reglas (idéntico al CATALOGO del backend)
// -------------------------------------------------------------------------
const REGLAS: ReglaInfo[] = [
  { numero: 1, premisa: "es fin de semana o domingo (A o B)", conclusion: "Aumentar la compra de mercadería (C) y surtir para mañana, tarde y noche (D)", formal: "A ∨ B → C ∧ D", tipo: "sugerencia", deduce: ["C", "D"] },
  { numero: 2, premisa: "hay partido Boca/River (E)", conclusion: "Planificar turnos temprano y tarde (F)", formal: "E → F", tipo: "sugerencia", deduce: ["F"] },
  { numero: 3, premisa: "hay partido Boca/River (E)", conclusion: "Comprar bebidas de forma gradual (G) y no de golpe (H)", formal: "E → G ∧ H", tipo: "sugerencia", deduce: ["G", "H"] },
  { numero: 4, premisa: "hay Desfile del 23 de Agosto (I) y la competencia es alta (J)", conclusion: "Reducir la expectativa de demanda (K) y evitar el sobrestock (L)", formal: "I ∧ J → K ∧ L", tipo: "sugerencia", deduce: ["K", "L"] },
  { numero: 5, premisa: "la temperatura es fría (M)", conclusion: "Ofrecer menú caliente (sopas) (N)", formal: "M → N", tipo: "sugerencia", deduce: ["N"] },
  { numero: 6, premisa: "la temperatura es fría (M)", conclusion: "Mantener el menú habitual y ofrecer sándwiches y pizzas (O, P)", formal: "M → O ∧ P", tipo: "sugerencia", deduce: ["O", "P"] },
  { numero: 7, premisa: "es quincena (Q), el clima es soleado (R) y hay reservas de grupos grandes (S)", conclusion: "Se espera alta bebida y baja comida (T)", formal: "Q ∧ R ∧ S → T", tipo: "sugerencia", deduce: ["T"] },
  { numero: 8, premisa: "se espera alta bebida y baja comida (T)", conclusion: "Aumentar la compra de destilados y snacks (U)", formal: "T → U", tipo: "sugerencia", deduce: ["U"] },
  { numero: 9, premisa: "se espera alta bebida y baja comida (T)", conclusion: "Reducir la compra de vegetales (V)", formal: "T → V", tipo: "sugerencia", deduce: ["V"] },
  { numero: 10, premisa: "el tipo de cliente es Familia (W)", conclusion: "Los comensales prefieren menú al plato (X)", formal: "W → X", tipo: "sugerencia", deduce: ["X"] },
  { numero: 11, premisa: "el tipo de cliente es Jóvenes (Y)", conclusion: "Los comensales prefieren bebidas y sándwiches (Z)", formal: "Y → Z", tipo: "sugerencia", deduce: ["Z"] },
  { numero: 12, premisa: "el producto es cerveza (AA)", conclusion: "Prioridad de compra alta y rotación muy rápida (AB)", formal: "AA → AB", tipo: "sugerencia", deduce: ["AB"] },
  { numero: 13, premisa: "el producto es pre-pizza, queso, jamón o salsa (AC)", conclusion: "Prioridad de compra alta y rotación rápida (AD)", formal: "AC → AD", tipo: "sugerencia", deduce: ["AD"] },
  { numero: 14, premisa: "la tarea es compra diaria (AE)", conclusion: "Desplazarse a los mercados favoritos (AF)", formal: "AE → AF", tipo: "sugerencia", deduce: ["AF"] },
  { numero: 15, premisa: "la tarea es compra diaria (AE)", conclusion: "Pagar con efectivo, transferencia o tarjeta (AG)", formal: "AE → AG", tipo: "sugerencia", deduce: ["AG"] },
  { numero: 16, premisa: "la dueña no está disponible (AH)", conclusion: "Delegar la compra a la encargada de caja (AI)", formal: "AH → AI", tipo: "sugerencia", deduce: ["AI"] },
  { numero: 17, premisa: "el producto es hielo o cerveza (AJ o AA)", conclusion: "Comprar a proveedores fijos (AK)", formal: "AJ ∨ AA → AK", tipo: "sugerencia", deduce: ["AK"] },
  { numero: 18, premisa: "el local favorito no sostiene el precio (AL) y otro local tiene precio más barato (AM)", conclusion: "Cambiar de local/proveedor (AN)", formal: "AL ∧ AM → AN", tipo: "sugerencia", deduce: ["AN"] },
  { numero: 19, premisa: "el producto es bebida blanca, gaseosa o vino (AO)", conclusion: "Almacenar en el depósito (AP)", formal: "AO → AP", tipo: "sugerencia", deduce: ["AP"] },
  { numero: 20, premisa: "ingresa mercadería nueva (AQ)", conclusion: "Ubicar lo nuevo atrás y lo viejo adelante (PEPS/FIFO) (AR)", formal: "AQ → AR", tipo: "sugerencia", deduce: ["AR"] },
  { numero: 21, premisa: "el producto es carne o comida diaria (AS)", conclusion: "Guardar poco tiempo y comprar a diario (AT)", formal: "AS → AT", tipo: "sugerencia", deduce: ["AT"] },
  { numero: 22, premisa: "el producto es carne (AU)", conclusion: "Separar en porciones con folex (AV) y registrar la carne en folex (AW)", formal: "AU → AV ∧ AW", tipo: "sugerencia", deduce: ["AV", "AW"] },
  { numero: 23, premisa: "la carne ya está fraccionada en folex (AW)", conclusion: "Congelar de inmediato (AX)", formal: "AW → AX", tipo: "sugerencia", deduce: ["AX"] },
  { numero: 24, premisa: "ingresa una comanda de carne (AY)", conclusion: "Sacar la porción congelada directo a la plancha (AZ)", formal: "AY → AZ", tipo: "sugerencia", deduce: ["AZ"] },
  { numero: 25, premisa: "llega mercadería al local (BA)", conclusion: "Acomodar lugares y conservar para las horas pico (BB)", formal: "BA → BB", tipo: "sugerencia", deduce: ["BB"] },
  { numero: 26, premisa: "hay un faltante crítico (BC) y hay negocios cercanos abiertos (BD)", conclusion: "Mandar un empleado a comprar de urgencia (BE)", formal: "BC ∧ BD → BE", tipo: "sugerencia", deduce: ["BE"] },
  { numero: 27, premisa: "hay un faltante crítico (BC), es domingo por la tarde (BF) y las carnicerías están cerradas (BG)", conclusion: "Dar de baja el producto y ofrecer una alternativa (BH)", formal: "BC ∧ BF ∧ BG → BH", tipo: "alerta", deduce: ["BH"] },
  { numero: 28, premisa: "el color de la carne es oscuro (BI)", conclusion: "Separarla de la venta y cocinarla para animales de la calle (BJ)", formal: "BI → BJ", tipo: "alerta", deduce: ["BJ"] },
  { numero: 29, premisa: "aumentó el costo de la carne (BK)", conclusion: "Trasladar el aumento al precio del plato (BL)", formal: "BK → BL", tipo: "sugerencia", deduce: ["BL"] },
  { numero: 30, premisa: "aumentó el costo de la bebida (BM)", conclusion: "Mantener el precio de la bebida para fidelizar (BN)", formal: "BM → BN", tipo: "sugerencia", deduce: ["BN"] },
];

// Diccionario canónico completo (copia fiel de marcos.py, 66 proposiciones).
const PROPOSICIONES: Proposiciones = {
  A: { desc: "Día es Fin de semana", categoria: "Contexto", ranura: "dia", valor: "fin_de_semana" },
  B: { desc: "Día es Domingo", categoria: "Contexto", ranura: "dia", valor: "domingo" },
  C: { desc: "Aumentar compra de mercadería", categoria: "Accion", ranura: "compra", valor: "aumentar" },
  D: { desc: "Surtir para mañana, tarde y noche", categoria: "Accion", ranura: "turnos_abastecimiento", valor: "todos" },
  E: { desc: "Evento es Partido Boca/River", categoria: "Contexto", ranura: "evento", valor: "boca_river" },
  F: { desc: "Planificar turnos temprano y tarde", categoria: "Accion", ranura: "turnos_personal", valor: "temprano_y_tarde" },
  G: { desc: "Comprar bebidas de forma gradual", categoria: "Accion", ranura: "estrategia_bebida", valor: "gradual" },
  H: { desc: "No comprar bebidas de golpe", categoria: "Accion", ranura: "estrategia_bebida", valor: "no_de_golpe" },
  I: { desc: "Evento es Desfile 23 de Agosto", categoria: "Contexto", ranura: "evento", valor: "desfile_23_agosto" },
  J: { desc: "Competencia es Alta", categoria: "Contexto", ranura: "competencia", valor: "alta" },
  K: { desc: "Reducir expectativa de demanda", categoria: "Accion", ranura: "expectativa_demanda", valor: "reducida" },
  L: { desc: "Evitar sobrestock", categoria: "Accion", ranura: "riesgo_stock", valor: "evitar_sobrestock" },
  M: { desc: "Temperatura es frío", categoria: "Contexto", ranura: "temperatura", valor: "frio" },
  N: { desc: "Ofrecer menú caliente (sopas)", categoria: "Accion", ranura: "oferta_menu", valor: "caliente_sopas" },
  O: { desc: "Mantener menú habitual", categoria: "Accion", ranura: "oferta_menu", valor: "mantener_habitual" },
  P: { desc: "Ofrecer sándwiches y pizzas", categoria: "Accion", ranura: "oferta_menu", valor: "sandwiches_pizzas" },
  Q: { desc: "Fecha es quincena o cobro", categoria: "Contexto", ranura: "es_quincena", valor: true },
  R: { desc: "Clima es soleado", categoria: "Contexto", ranura: "clima", valor: "soleado" },
  S: { desc: "Reservas son grupos grandes", categoria: "Cliente", ranura: "reservas", valor: "grupos_grandes" },
  T: { desc: "Comportamiento es Alta Bebida y Baja Comida", categoria: "Cliente", ranura: "comportamiento", valor: "alta_bebida_baja_comida" },
  U: { desc: "Aumentar compra de destilados y snacks", categoria: "Accion", ranura: "compras_especificas", valor: "mas_destilados_snacks" },
  V: { desc: "Reducir compra de vegetales", categoria: "Accion", ranura: "compras_especificas", valor: "menos_vegetales" },
  W: { desc: "Tipo de cliente es Familia", categoria: "Cliente", ranura: "tipo", valor: "familia" },
  X: { desc: "Preferencia es Menú al plato", categoria: "Cliente", ranura: "preferencia", valor: "menu_al_plato" },
  Y: { desc: "Tipo de cliente es Jóvenes", categoria: "Cliente", ranura: "tipo", valor: "jovenes" },
  Z: { desc: "Preferencia es Bebidas y sándwiches", categoria: "Cliente", ranura: "preferencia", valor: "bebidas_y_sandwiches" },
  AA: { desc: "Producto es Cerveza", categoria: "Insumo", ranura: "nombre", valor: "cerveza" },
  AB: { desc: "Prioridad de compra es Alta y Rotación muy rápida", categoria: "Accion", ranura: "prioridad_rotacion", valor: "alta_muy_rapida" },
  AC: { desc: "Producto es Pre-pizza, Queso, Jamón o Salsa", categoria: "Insumo", ranura: "categoria", valor: "pizza_y_aderezos" },
  AD: { desc: "Prioridad de compra es Alta y Rotación rápida", categoria: "Accion", ranura: "prioridad_rotacion", valor: "alta_rapida" },
  AE: { desc: "Tarea es Compra Diaria", categoria: "Operacion", ranura: "tarea", valor: "compra_diaria" },
  AF: { desc: "Desplazarse a mercados favoritos", categoria: "Accion", ranura: "metodo_compra", valor: "mercados_favoritos" },
  AG: { desc: "Pagar con Efectivo, Transferencia o Tarjeta", categoria: "Accion", ranura: "medios_pago", valor: "efectivo_transferencia_tarjeta" },
  AH: { desc: "Dueña no está disponible", categoria: "Operacion", ranura: "duena_disponible", valor: false },
  AI: { desc: "Delegar compra a Encargada de caja", categoria: "Accion", ranura: "delegacion", valor: "encargada_caja" },
  AJ: { desc: "Producto es Hielo", categoria: "Insumo", ranura: "nombre", valor: "hielo" },
  AK: { desc: "Origen de compra son Proveedores Fijos", categoria: "Accion", ranura: "origen_compra", valor: "proveedores_fijos" },
  AL: { desc: "Local favorito no sostiene precio", categoria: "Proveedor", ranura: "sostiene_precio", valor: false },
  AM: { desc: "Otro local tiene precio más barato", categoria: "Proveedor", ranura: "precio_mas_barato", valor: true },
  AN: { desc: "Cambiar de local/proveedor", categoria: "Accion", ranura: "decision_proveedor", valor: "cambiar_proveedor" },
  AO: { desc: "Producto es Bebida Blanca, Gaseosa o Vino", categoria: "Insumo", ranura: "categoria", valor: "bebidas_generales" },
  AP: { desc: "Destino de almacenamiento es Depósito", categoria: "Accion", ranura: "almacenamiento", valor: "deposito" },
  AQ: { desc: "Ingresa mercadería nueva", categoria: "Operacion", ranura: "tarea", valor: "ingreso_mercaderia" },
  AR: { desc: "Ubicar nuevo atrás y viejo adelante (FIFO / PEPS)", categoria: "Accion", ranura: "criterio_estiba", valor: "peps_fifo" },
  AS: { desc: "Producto es Carne o Comida Diaria", categoria: "Insumo", ranura: "categoria", valor: "perecedero_diario" },
  AT: { desc: "Tiempo de guardado corto y compra diaria", categoria: "Accion", ranura: "politica_stock", valor: "guardado_corto_diario" },
  AU: { desc: "Producto es Carne", categoria: "Insumo", ranura: "nombre", valor: "carne" },
  AV: { desc: "Separar en porciones con folex", categoria: "Accion", ranura: "manipulacion", valor: "fraccionar_con_folex" },
  AW: { desc: "Producto es Carne en folex", categoria: "Insumo", ranura: "estado", valor: "fraccionada_en_folex" },
  AX: { desc: "Congelar", categoria: "Accion", ranura: "conservacion", valor: "congelar" },
  AY: { desc: "Ingresa comanda de Carne", categoria: "Operacion", ranura: "comanda", valor: "carne" },
  AZ: { desc: "Sacar porción congelada directo a plancha", categoria: "Accion", ranura: "coccion", valor: "directo_a_plancha" },
  BA: { desc: "Llega mercadería al local", categoria: "Operacion", ranura: "tarea", valor: "llegada_mercaderia" },
  BB: { desc: "Acomodar lugares y conservar para horas pico", categoria: "Accion", ranura: "operacion_salon", valor: "preparar_para_pico" },
  BC: { desc: "Momento es Crítico y Falta Insumo", categoria: "Operacion", ranura: "quiebre_stock_critico", valor: true },
  BD: { desc: "Negocios cercanos abiertos", categoria: "Proveedor", ranura: "cercanos_abiertos", valor: true },
  BE: { desc: "Mandar empleado a comprar", categoria: "Accion", ranura: "gestion_crisis", valor: "comprar_urgencia_empleado" },
  BF: { desc: "Día es Domingo por la tarde", categoria: "Contexto", ranura: "horario_critico", valor: "domingo_tarde" },
  BG: { desc: "Carnicerías están cerradas", categoria: "Proveedor", ranura: "carnicerias_abiertas", valor: false },
  BH: { desc: "Dar de baja producto y ofrecer alternativa", categoria: "Accion", ranura: "gestion_crisis", valor: "baja_producto_y_alternativa" },
  BI: { desc: "Color de carne es oscuro", categoria: "Insumo", ranura: "apariencia_carne", valor: "color_oscuro" },
  BJ: { desc: "Separar de venta y cocinar para animales de la calle", categoria: "Accion", ranura: "destino_merma", valor: "separar_y_cocinar_animales" },
  BK: { desc: "Aumenta costo de carne", categoria: "Insumo", ranura: "aumento_costo_carne", valor: true },
  BL: { desc: "Aumenta precio de plato", categoria: "Accion", ranura: "ajuste_precio", valor: "trasladar_al_plato" },
  BM: { desc: "Aumenta costo de bebida", categoria: "Insumo", ranura: "aumento_costo_bebida", valor: true },
  BN: { desc: "Mantener precio de bebida", categoria: "Accion", ranura: "ajuste_precio", valor: "mantener_precio_bebida" },
};

const ahora = Date.now() / 1000;
const HISTORIAL: Historial = {
  consultas: [
    { id: 43, ts: ahora - 3600, fuente: "texto", texto: "es domingo por la tarde, hay quiebre de stock y las carnicerías están cerradas", iniciales: ["BF", "B", "BC", "BG"], reglas: [1, 27] },
    { id: 42, ts: ahora - 7200, fuente: "texto", texto: "es quincena y hace sol", iniciales: ["Q", "R"], reglas: [] },
    { id: 41, ts: ahora - 9000, fuente: "texto", texto: "hace frío y vienen familias", iniciales: ["M", "W"], reglas: [5, 6, 10] },
    { id: 40, ts: ahora - 86400, fuente: "caso", texto: "Caso 2", iniciales: ["Q", "R", "S"], reglas: [7, 8, 9] },
    { id: 39, ts: ahora - 90000, fuente: "texto", texto: "hay partido boca river", iniciales: ["E"], reglas: [2, 3] },
    { id: 38, ts: ahora - 100000, fuente: "hechos", texto: "", iniciales: ["AA", "AJ"], reglas: [12, 17] },
    { id: 37, ts: ahora - 170000, fuente: "texto", texto: "llegó mercadería y hay carne", iniciales: ["BA", "AU"], reglas: [25, 22, 23] },
    { id: 36, ts: ahora - 200000, fuente: "texto", texto: "la carne se ve oscura", iniciales: ["BI"], reglas: [28] },
    { id: 35, ts: ahora - 250000, fuente: "texto", texto: "compra diaria y no está la dueña", iniciales: ["AE", "AH"], reglas: [14, 15, 16] },
    { id: 34, ts: ahora - 300000, fuente: "texto", texto: "subió la carne y la bebida", iniciales: ["BK", "BM"], reglas: [29, 30] },
  ],
};

const ESTADISTICAS: Estadisticas = {
  total_consultas: 43,
  reglas: {
    "1": { disparos: 9, aplicadas: 4, exitos: 3, fracasos: 1, certeza: 0.67 },
    "2": { disparos: 5, aplicadas: 0, exitos: 0, fracasos: 0, certeza: null },
    "3": { disparos: 5, aplicadas: 0, exitos: 0, fracasos: 0, certeza: null },
    "5": { disparos: 12, aplicadas: 6, exitos: 5, fracasos: 1, certeza: 0.75 },
    "6": { disparos: 12, aplicadas: 5, exitos: 4, fracasos: 1, certeza: 0.71 },
    "7": { disparos: 7, aplicadas: 4, exitos: 3, fracasos: 1, certeza: 0.67 },
    "8": { disparos: 7, aplicadas: 3, exitos: 2, fracasos: 1, certeza: 0.6 },
    "9": { disparos: 7, aplicadas: 2, exitos: 1, fracasos: 1, certeza: 0.5 },
    "10": { disparos: 11, aplicadas: 7, exitos: 6, fracasos: 1, certeza: 0.78 },
    "12": { disparos: 6, aplicadas: 0, exitos: 0, fracasos: 0, certeza: null },
    "14": { disparos: 4, aplicadas: 0, exitos: 0, fracasos: 0, certeza: null },
    "17": { disparos: 6, aplicadas: 1, exitos: 1, fracasos: 0, certeza: 0.67 },
    "22": { disparos: 3, aplicadas: 1, exitos: 1, fracasos: 0, certeza: 0.67 },
    "25": { disparos: 3, aplicadas: 0, exitos: 0, fracasos: 0, certeza: null },
    "26": { disparos: 4, aplicadas: 2, exitos: 2, fracasos: 0, certeza: 0.75 },
    "27": { disparos: 4, aplicadas: 3, exitos: 2, fracasos: 1, certeza: 0.6 },
    "28": { disparos: 2, aplicadas: 1, exitos: 1, fracasos: 0, certeza: 0.67 },
    "29": { disparos: 3, aplicadas: 1, exitos: 0, fracasos: 1, certeza: 0.33 },
    "30": { disparos: 3, aplicadas: 1, exitos: 1, fracasos: 0, certeza: 0.67 },
  },
};

function esCrisis(texto: string): boolean {
  const t = texto.toLowerCase();
  return t.includes("quiebre") || t.includes("carnicer") || t.includes("faltante") || t.includes("domingo");
}

function esQuincenaSol(texto: string): boolean {
  const t = texto.toLowerCase();
  return (t.includes("quincena") || t.includes("cobro") || t.includes("sol")) && !esCrisis(t);
}

// -------------------------------------------------------------------------
// Reglas custom del usuario (POST /reglas/validar, CRUD /reglas[/custom])
// -------------------------------------------------------------------------

/** Store en memoria: arranca con una regla de ejemplo, CRUD la muta. */
const CUSTOM: ReglaCustom[] = [
  {
    id: 1,
    antecedentes: ["M", "W"],
    consecuentes: ["U"],
    descripcion: "Frío + familias: reforzar snacks y destilados en barra",
    salience: 0,
    ts: Date.now() / 1000 - 86400,
    activa: true,
  },
];
let proxIdCustom = 2;

const RE_COD = /[A-Z]{1,2}/g;

/** Antecedentes de una regla base parseados del campo formal ("A ∨ B → C ∧ D"). */
function antecedentesDe(formal: string): string[] {
  return (formal.split("→")[0] ?? "").match(RE_COD) ?? [];
}

interface ReglaBase {
  n: number;
  ant: string[]; // antecedentes (premisas)
  cons: string[]; // consecuentes (deduce)
  or: boolean; // premisas unidas por OR (no AND)
}

const BASE: ReglaBase[] = REGLAS.map((r) => {
  const izq = r.formal.split("→")[0] ?? "";
  return { n: r.numero, ant: antecedentesDe(r.formal), cons: r.deduce, or: izq.includes("∨") };
});

const setEq = (a: string[], b: string[]) =>
  a.length === b.length && a.every((x) => b.includes(x));
const subsetOf = (a: string[], b: string[]) => a.every((x) => b.includes(x));
const inter = (a: string[], b: string[]) => a.filter((x) => b.includes(x));

function descDe(codigo: string): string {
  return PROPOSICIONES[codigo]?.desc ?? codigo;
}

/** Simulación determinista del contrato POST /reglas/validar. */
function validarReglaMock(body: ReglaNueva): ValidacionRegla {
  const ant = [...new Set((body.antecedentes ?? []).map((c) => c.toUpperCase()))];
  const con = [...new Set((body.consecuentes ?? []).map((c) => c.toUpperCase()))];

  const errores: string[] = [];
  if (ant.length === 0) errores.push("La regla necesita al menos un antecedente.");
  if (con.length === 0) errores.push("La regla necesita al menos un consecuente.");
  const desconocidos = [...ant, ...con].filter((c) => !PROPOSICIONES[c]);
  if (desconocidos.length)
    errores.push(`Códigos desconocidos en el diccionario: ${desconocidos.join(", ")}.`);
  const circulares = inter(ant, con);
  if (circulares.length)
    errores.push(
      `Regla circular trivial: ${circulares.join(", ")} figura como premisa y conclusión a la vez.`
    );

  // -- Contradicciones ----------------------------------------------------
  const contradicciones: Contradiccion[] = [];
  // insatisfacible: dos premisas asignan valores distintos a la misma ranura
  const ranurasVistas = new Map<string, { codigo: string; valor: unknown }>();
  const paresReportados = new Set<string>();
  for (const c of ant) {
    const p = PROPOSICIONES[c];
    if (!p?.ranura) continue;
    const prev = ranurasVistas.get(p.ranura);
    if (prev && JSON.stringify(prev.valor) !== JSON.stringify(p.valor) && !paresReportados.has(p.ranura)) {
      paresReportados.add(p.ranura);
      contradicciones.push({
        tipo: "insatisfacible",
        regla: null,
        explicacion: `“${descDe(prev.codigo)}” (${prev.codigo}) y “${p.desc}” (${c}) asignan valores distintos a la ranura «${p.ranura}»: las premisas nunca pueden cumplirse juntas.`,
      });
    } else if (!prev) {
      ranurasVistas.set(p.ranura, { codigo: c, valor: p.valor });
    }
  }
  // conflicto_acciones / ciclo contra reglas base
  for (const b of BASE) {
    if (b.or || !setEq(b.ant, ant)) continue;
    if (setEq(b.cons, con)) continue; // idéntica va por solapamiento
    if (con.some((c) => !b.cons.includes(c))) {
      contradicciones.push({
        tipo: "conflicto_acciones",
        regla: b.n,
        explicacion: `Con exactamente las mismas premisas que R${b.n} (${b.ant.join(" ∧ ")}), la nueva regla concluye ${con.filter((c) => !b.cons.includes(c)).join(", ")} en lugar de ${b.cons.join(", ")}: el motor elegiría por salience y una de las dos acciones quedaría opacada.`,
      });
    }
  }
  for (const b of BASE) {
    // ciclo: R_b consume alguno de nuestros consecuentes y produce alguno de
    // nuestros antecedentes → agregar la regla cierra un bucle a⇄c.
    const cierra = inter(b.cons, ant);
    const usa = inter(b.ant, con);
    if (cierra.length && usa.length) {
      contradicciones.push({
        tipo: "ciclo",
        regla: b.n,
        explicacion: `R${b.n} deduce ${cierra.join(", ")} usando ${usa.join(", ")}; la nueva regla deduce ${usa.join(", ")} a partir de ${cierra.join(", ")}, cerrando un bucle de encadenamiento.`,
      });
      break;
    }
  }

  // -- Solapamientos ------------------------------------------------------
  const solapamientos: Solapamiento[] = [];
  for (const b of BASE) {
    if (setEq(b.ant, ant)) {
      if (setEq(b.cons, con)) {
        solapamientos.push({
          tipo: "identica",
          regla: b.n,
          explicacion: `Es exactamente R${b.n} (${b.ant.join(" ∧ ")} → ${b.cons.join(" ∧ ")}): no aporta conocimiento nuevo.`,
        });
      }
      continue; // mismas premisas distintos fines ya es conflicto_acciones
    }
    if (!b.or && subsetOf(b.ant, ant) && subsetOf(con, b.cons) && (ant.length > b.ant.length || con.length < b.cons.length)) {
      solapamientos.push({
        tipo: "subsumida",
        regla: b.n,
        explicacion: `Queda subsumida por R${b.n}: sus premisas son más estrictas (${ant.join(" ∧ ")}) y sus conclusiones ya las produce R${b.n} en más escenarios.`,
      });
      continue;
    }
    if (!b.or && subsetOf(ant, b.ant) && subsetOf(b.cons, con) && (ant.length < b.ant.length || con.length > b.cons.length)) {
      solapamientos.push({
        tipo: "subsume",
        regla: b.n,
        explicacion: `Subsuma a R${b.n}: dispara con menos premisas (${ant.join(" ∧ ")}) y produce ${inter(con, b.cons).join(", ")} igual que ella — R${b.n} quedaría redundante.`,
      });
      continue;
    }
    const compartidos = inter(con, b.cons);
    if (compartidos.length) {
      solapamientos.push({
        tipo: "mismo_consecuente",
        regla: b.n,
        explicacion: `Concluye ${compartidos.join(", ")}, que también deduce R${b.n} (${b.ant.join(" ∧ ")} → ${b.cons.join(" ∧ ")}).`,
      });
    }
  }

  const identica = solapamientos.some((s) => s.tipo === "identica");
  const subsume = solapamientos.some((s) => s.tipo === "subsume");
  const insatisfacible = contradicciones.some((c) => c.tipo === "insatisfacible");
  const nuncaDispara = insatisfacible || ant.length >= 4;

  const habilita = BASE.filter(
    (b) => b.ant.length > 0 && subsetOf(b.ant, con)
  ).map((b) => b.n);

  // -- Impacto simulado ---------------------------------------------------
  const escenarios = 240;
  const nuevos =
    nuncaDispara || identica ? 0 : Math.max(3, 24 - ant.length * 4); // menos premisas → más cobertura
  const habilitados = nuncaDispara ? 0 : habilita.length * 6;
  const impacto: ImpactoRegla = {
    veredicto: "neutro",
    resumen: "",
    escenarios_simulados: escenarios,
    decisiones_antes: 120,
    decisiones_despues: 120 + nuevos + habilitados,
    conflictos_antes: 8,
    conflictos_despues: 8 + contradicciones.length,
    escenarios_nuevos_con_decision: nuevos,
    habilita_reglas: habilita,
    nunca_dispara: nuncaDispara,
    razones: [],
  };

  if (insatisfacible) {
    impacto.razones.push("Las premisas son insatisfacibles: la regla no puede disparar en ningún escenario.");
  } else if (nuncaDispara) {
    impacto.razones.push(
      `Combinación de ${ant.length} premisas tan específica que no apareció en ninguno de los ${escenarios} escenarios simulados.`
    );
  }
  if (contradicciones.length) {
    impacto.razones.push(
      `Genera ${contradicciones.length} contradicci${contradicciones.length === 1 ? "ón" : "ones"} con la base actual.`
    );
  }
  if (identica) {
    impacto.razones.push("Es idéntica a una regla existente: no cambia ninguna decisión.");
  }
  if (subsume) {
    impacto.razones.push("Es más general que una regla existente: cubre más escenarios pero la vuelve redundante.");
  }
  if (nuevos > 0) {
    impacto.razones.push(`Da decisión a ${nuevos} escenarios que hoy quedaban sin respuesta del motor.`);
  }
  if (habilita.length) {
    impacto.razones.push(`Habilita en cascada a ${habilita.map((n) => `R${n}`).join(", ")}, que hoy no podían disparar solas.`);
  }
  if (!impacto.razones.length) {
    impacto.razones.push("No se detectaron efectos relevantes sobre las decisiones simuladas.");
  }

  if (errores.length) {
    impacto.veredicto = "invalida";
    impacto.resumen = "La regla tiene errores de forma y no se puede evaluar.";
    impacto.decisiones_despues = impacto.decisiones_antes;
    impacto.conflictos_despues = impacto.conflictos_antes;
    impacto.escenarios_nuevos_con_decision = 0;
    impacto.habilita_reglas = [];
    impacto.nunca_dispara = false;
  } else if (contradicciones.length) {
    impacto.veredicto = "empeora";
    impacto.resumen = "La regla contradice la base de conocimiento actual.";
  } else if (identica || (solapamientos.some((s) => s.tipo === "subsumida") && nuevos === 0)) {
    impacto.veredicto = "neutro";
    impacto.resumen = identica
      ? `Ya existe una regla equivalente (${`R${solapamientos[0].regla}`}): no cambia ninguna decisión.`
      : "No aporta cobertura nueva sobre los escenarios simulados.";
  } else if (subsume) {
    impacto.veredicto = "mixto";
    impacto.resumen = "Amplía la cobertura del motor pero pisa una regla existente.";
  } else if (nuncaDispara) {
    impacto.veredicto = "neutro";
    impacto.resumen = "No cambiaría ninguna decisión: la regla nunca llegaría a disparar.";
  } else if (nuevos > 0 || habilita.length > 0) {
    impacto.veredicto = "mejora";
    impacto.resumen = "Cubre escenarios que hoy quedan sin decisión del motor.";
  } else {
    impacto.veredicto = "neutro";
    impacto.resumen = "Impacto neutro sobre las decisiones simuladas.";
  }

  return {
    valida: errores.length === 0,
    errores,
    contradicciones,
    solapamientos,
    impacto,
  };
}

/** Agrega pasos de traza "R_C<id>" a un resultado si disparan reglas custom. */
function conCustom(res: ResultadoConsulta): ResultadoConsulta {
  const activas = CUSTOM.filter((r) => r.activa);
  if (!activas.length) return res;
  const memoria = new Set([...(res.iniciales ?? []), ...(res.deducidas ?? [])]);
  const traza = [...(res.traza ?? [])];
  const deducidas = [...(res.deducidas ?? [])];
  const disparadas = [...(res.reglas_disparadas ?? [])];
  let tocada = false;
  for (const r of activas) {
    if (!r.antecedentes.every((a) => memoria.has(a))) continue;
    tocada = true;
    const nuevas = r.consecuentes.filter((c) => !memoria.has(c));
    for (const c of r.consecuentes) {
      if (!memoria.has(c)) {
        memoria.add(c);
        deducidas.push(c);
      }
    }
    traza.push({
      regla: `C${r.id}`,
      etiqueta: `R_C${r.id}`,
      premisa: r.antecedentes.map((a) => `${descDe(a)} (${a})`).join(" y "),
      conclusion: `${r.descripcion} → ${r.consecuentes.map((c) => `${descDe(c)} (${c})`).join(", ")}`,
      formal: `${r.antecedentes.join(" ∧ ")} → ${r.consecuentes.join(" ∧ ")}`,
      tipo: "sugerencia",
      deduce: nuevas.length ? nuevas : r.consecuentes,
      custom: true,
    });
    disparadas.push(`C${r.id}`);
  }
  if (!tocada) return res;
  return {
    ...res,
    memoria: [...memoria],
    deducidas,
    traza,
    reglas_disparadas: disparadas,
    disparos: (res.disparos ?? res.traza.length) + (traza.length - res.traza.length),
  };
}

// -------------------------------------------------------------------------
// Motor mock genérico: encadenamiento hacia adelante booleano sobre las 30
// reglas base (puerto del comportamiento de MotorCompleto + grafos.py +
// preguntas.py). Lo usa /consultar con {hechos} para que CUALQUIER conjunto
// de proposiciones produzca un resultado coherente — la vista Terminal lo
// necesita para sus hechos acumulativos arbitrarios.
// -------------------------------------------------------------------------

const REGLAS_ALERTA = new Set([27, 28]);

/** Códigos que alguna regla concluye: no son observables (preguntas.py). */
const CONCLUIBLES = new Set(BASE.flatMap((b) => b.cons));

function motorMock(codigos: string[]): ResultadoConsulta {
  const iniciales = codigos.filter((c) => PROPOSICIONES[c]);
  const noReconocidos = codigos.filter((c) => !PROPOSICIONES[c]);
  const memoria = [...iniciales];
  const enMemoria = new Set(memoria);
  const traza: PasoTraza[] = [];
  const evaluadas = new Set<number>(); // dispararon o quedaron sin aporte

  // Punto fijo: las reglas base disparan a lo sumo una vez y en orden.
  let cambio = true;
  while (cambio) {
    cambio = false;
    for (const b of BASE) {
      if (evaluadas.has(b.n)) continue;
      const dispara = b.or
        ? b.ant.some((a) => enMemoria.has(a))
        : b.ant.every((a) => enMemoria.has(a));
      if (!dispara) continue;
      const nuevas = b.cons.filter((c) => !enMemoria.has(c));
      if (!nuevas.length) {
        evaluadas.add(b.n); // guarda NOT: no aporta nada nuevo, no figura en traza
        continue;
      }
      evaluadas.add(b.n);
      for (const c of nuevas) {
        enMemoria.add(c);
        memoria.push(c);
      }
      const r = REGLAS[b.n - 1];
      traza.push({
        regla: r.numero,
        etiqueta: etiquetaRegla(r.numero),
        premisa: r.premisa,
        conclusion: r.conclusion,
        formal: r.formal,
        tipo: r.tipo,
        deduce: nuevas,
      });
      cambio = true;
    }
  }

  const deducidas = memoria.slice(iniciales.length);

  // -- Grafos (puerto de construir_grafo_inferencia/decisiones de grafos.py)
  const nodos = new Map<string, { id: string; tipo: string; etiqueta: string; ciclo: number; alerta?: boolean }>();
  const aristas: { origen: string; destino: string; tipo: string; ciclo: number }[] = [];
  for (const c of iniciales) {
    nodos.set(c, { id: c, tipo: "inicial", etiqueta: `${c}: ${descDe(c)}`, ciclo: 0 });
  }
  traza.forEach((paso, i) => {
    const ciclo = i + 1;
    const b = BASE.find((x) => x.n === paso.regla);
    if (!b) return; // regla custom: conCustom la agrega después, sin grafo base
    const rid = `R${b.n}`;
    nodos.set(rid, {
      id: rid,
      tipo: "regla",
      etiqueta: rid,
      ciclo,
      alerta: REGLAS_ALERTA.has(b.n) || undefined,
    });
    const estilo = b.or ? "or" : "premisa";
    for (const premisa of b.ant) {
      if (enMemoria.has(premisa)) {
        aristas.push({ origen: premisa, destino: rid, tipo: estilo, ciclo });
      }
    }
    for (const cons of b.cons) {
      aristas.push({ origen: rid, destino: cons, tipo: "conclusion", ciclo });
      if (!nodos.has(cons)) {
        nodos.set(cons, {
          id: cons,
          tipo: PROPOSICIONES[cons]?.categoria === "Accion" ? "accion" : "deducida",
          etiqueta: `${cons}: ${descDe(cons)}`,
          ciclo,
        });
      }
    }
  });
  const inferencia = { nodos: [...nodos.values()], aristas };

  const acciones = new Set(inferencia.nodos.filter((n) => n.tipo === "accion").map((n) => n.id));
  const incluir = new Set(acciones);
  const cola = [...acciones];
  while (cola.length) {
    const actual = cola.pop()!;
    for (const a of aristas) {
      if (a.destino === actual && !incluir.has(a.origen)) {
        incluir.add(a.origen);
        cola.push(a.origen);
      }
    }
  }
  const decisiones = {
    nodos: inferencia.nodos.filter((n) => incluir.has(n.id)),
    aristas: inferencia.aristas.filter((a) => incluir.has(a.origen) && incluir.has(a.destino)),
  };

  // -- Preguntas del motor (puerto de sugerir_preguntas de preguntas.py)
  const disparadas = new Set(traza.map((p) => p.regla));
  const preguntas_sugeridas: NonNullable<ResultadoConsulta["preguntas_sugeridas"]> = [];
  for (const b of BASE) {
    if (disparadas.has(b.n) || b.or || b.ant.length < 2) continue;
    const faltantes = b.ant.filter((a) => !enMemoria.has(a));
    if (faltantes.length !== 1 || !b.ant.some((a) => enMemoria.has(a))) continue;
    const faltante = faltantes[0];
    if (CONCLUIBLES.has(faltante)) continue;
    preguntas_sugeridas.push({
      regla: b.n,
      faltante,
      descripcion_faltante: descDe(faltante),
      presentes: b.ant.filter((a) => enMemoria.has(a)),
      pregunta: `¿${descDe(faltante)}?`,
    });
  }

  return {
    iniciales,
    no_reconocidos: noReconocidos,
    memoria,
    deducidas,
    traza,
    reglas_disparadas: traza.map((p) => p.regla),
    alertas: traza.filter((p) => p.tipo === "alerta"),
    disparos: traza.length,
    tope_alcanzado: false,
    preguntas_sugeridas,
    certezas: CERTEZAS,
    consulta_id: Math.floor(Math.random() * 1000) + 100,
    grafos: { inferencia, decisiones },
  };
}

export const mocks = {
  salud: (): Salud => SALUD,

  consultarTexto: (texto: string): ResultadoConsulta => {
    if (esCrisis(texto)) return conCustom({ ...CONSULTA_CRISIS, consulta_id: Math.floor(Math.random() * 1000) + 100 });
    if (esQuincenaSol(texto)) {
      // si el texto también menciona grupos, simulamos la cadena completa
      if (texto.toLowerCase().includes("grupo")) return mocks.consultarHechos(["Q", "R", "S"]);
      return conCustom({ ...CONSULTA_QUINCENA_SOL, consulta_id: Math.floor(Math.random() * 1000) + 100 });
    }
    return conCustom({ ...CONSULTA_FRIO_FAMILIA, consulta_id: Math.floor(Math.random() * 1000) + 100 });
  },

  consultarHechos: (hechos: string[]): ResultadoConsulta => {
    const set = [...new Set(hechos.map((h) => h.toUpperCase()))];
    return conCustom(motorMock(set));
  },

  consultarCaso: (numero: number): ResultadoConsulta => {
    if (numero === 2) return mocks.consultarHechos(["Q", "R", "S"]);
    if (numero === 3) return conCustom({ ...CONSULTA_CRISIS });
    return conCustom({ ...CONSULTA_FRIO_FAMILIA });
  },

  historial: (): Historial => HISTORIAL,
  estadisticas: (): Estadisticas => ESTADISTICAS,
  feedback: (_p: FeedbackRequest): FeedbackResponse => ({ estado: "ok" }),
  reglas: (): ReglaInfo[] => REGLAS,
  proposiciones: (): Proposiciones => PROPOSICIONES,

  validarRegla: (body: ReglaNueva): ValidacionRegla => validarReglaMock(body),

  reglasCustom: (): ReglasCustom => ({ reglas: CUSTOM.map((r) => ({ ...r })) }),

  crearRegla: (body: ReglaNueva): ReglaCreada => {
    const validacion = validarReglaMock(body);
    if (!body.descripcion?.trim()) {
      validacion.valida = false;
      validacion.errores = [...validacion.errores, "La regla necesita una descripción para guardarla."];
      validacion.impacto.veredicto = "invalida";
    }
    if (!validacion.valida) {
      throw new Error(
        `422 — La regla tiene errores: ${validacion.errores.join(" · ") || "inválida"}`
      );
    }
    const nueva: ReglaCustom = {
      id: proxIdCustom++,
      antecedentes: body.antecedentes.map((c) => c.toUpperCase()),
      consecuentes: body.consecuentes.map((c) => c.toUpperCase()),
      descripcion: body.descripcion.trim(),
      salience: body.salience ?? 0,
      ts: Date.now() / 1000,
      activa: true,
    };
    CUSTOM.push(nueva);
    return { id: nueva.id, validacion };
  },

  eliminarReglaCustom: (id: number): { estado: string } => {
    const i = CUSTOM.findIndex((r) => r.id === id);
    if (i < 0) throw new Error(`404 — No existe la regla custom C${id}.`);
    CUSTOM.splice(i, 1);
    return { estado: "ok" };
  },
};
