/**
 * Respuestas mock del contrato de API para desarrollar sin backend.
 * Se activan con VITE_USE_MOCKS=true (ver api.ts). Los datos reproducen el
 * comportamiento real del motor: caso frío+familia (R5,R6,R10), quincena+sol
 * con pregunta sugerida sobre R7, y crisis de domingo (R1 + alerta R27).
 */

import type {
  Estadisticas,
  FeedbackRequest,
  FeedbackResponse,
  Historial,
  Proposiciones,
  ReglaInfo,
  ResultadoConsulta,
  Salud,
} from "./types";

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

const PROPOSICIONES: Proposiciones = {
  A: { desc: "Día es Fin de semana", categoria: "Contexto", ranura: "dia", valor: "fin_de_semana" },
  B: { desc: "Día es Domingo", categoria: "Contexto", ranura: "dia", valor: "domingo" },
  C: { desc: "Aumentar compra de mercadería", categoria: "Accion", ranura: "compra", valor: "aumentar" },
  M: { desc: "Temperatura es frío", categoria: "Contexto", ranura: "temperatura", valor: "frio" },
  N: { desc: "Ofrecer menú caliente (sopas)", categoria: "Accion", ranura: "oferta_menu", valor: "caliente_sopas" },
  Q: { desc: "Fecha es quincena o cobro", categoria: "Contexto", ranura: "es_quincena", valor: true },
  R: { desc: "Clima es soleado", categoria: "Contexto", ranura: "clima", valor: "soleado" },
  S: { desc: "Reservas son grupos grandes", categoria: "Cliente", ranura: "reservas", valor: "grupos_grandes" },
  T: { desc: "Comportamiento es Alta Bebida y Baja Comida", categoria: "Cliente", ranura: "comportamiento", valor: "alta_bebida_baja_comida" },
  W: { desc: "Tipo de cliente es Familia", categoria: "Cliente", ranura: "tipo", valor: "familia" },
  BC: { desc: "Momento es Crítico y Falta Insumo", categoria: "Operacion", ranura: "quiebre_stock_critico", valor: true },
  BF: { desc: "Día es Domingo por la tarde", categoria: "Contexto", ranura: "horario_critico", valor: "domingo_tarde" },
  BG: { desc: "Carnicerías están cerradas", categoria: "Proveedor", ranura: "carnicerias_abiertas", valor: false },
  BH: { desc: "Dar de baja producto y ofrecer alternativa", categoria: "Accion", ranura: "gestion_crisis", valor: "baja_producto_y_alternativa" },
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

export const mocks = {
  salud: (): Salud => SALUD,

  consultarTexto: (texto: string): ResultadoConsulta => {
    if (esCrisis(texto)) return { ...CONSULTA_CRISIS, consulta_id: Math.floor(Math.random() * 1000) + 100 };
    if (esQuincenaSol(texto)) {
      // si el texto también menciona grupos, simulamos la cadena completa
      if (texto.toLowerCase().includes("grupo")) return mocks.consultarHechos(["Q", "R", "S"]);
      return { ...CONSULTA_QUINCENA_SOL, consulta_id: Math.floor(Math.random() * 1000) + 100 };
    }
    return { ...CONSULTA_FRIO_FAMILIA, consulta_id: Math.floor(Math.random() * 1000) + 100 };
  },

  consultarHechos: (hechos: string[]): ResultadoConsulta => {
    const set = new Set(hechos.map((h) => h.toUpperCase()));
    if (set.has("Q") && set.has("R") && set.has("S")) {
      return {
        iniciales: ["Q", "R", "S"],
        no_reconocidos: [],
        memoria: ["Q", "R", "S", "T", "U", "V"],
        deducidas: ["T", "U", "V"],
        traza: [
          { regla: 7, etiqueta: "R_G / R7", premisa: "es quincena (Q), el clima es soleado (R) y hay reservas de grupos grandes (S)", conclusion: "Se espera alta bebida y baja comida (T)", formal: "Q ∧ R ∧ S → T", tipo: "sugerencia", deduce: ["T"] },
          { regla: 8, etiqueta: "R_H / R8", premisa: "se espera alta bebida y baja comida (T)", conclusion: "Aumentar la compra de destilados y snacks (U)", formal: "T → U", tipo: "sugerencia", deduce: ["U"] },
          { regla: 9, etiqueta: "R_I / R9", premisa: "se espera alta bebida y baja comida (T)", conclusion: "Reducir la compra de vegetales (V)", formal: "T → V", tipo: "sugerencia", deduce: ["V"] },
        ],
        reglas_disparadas: [7, 8, 9],
        alertas: [],
        disparos: 3,
        tope_alcanzado: false,
        preguntas_sugeridas: [],
        certezas: CERTEZAS,
        consulta_id: Math.floor(Math.random() * 1000) + 100,
        grafos: {
          inferencia: {
            nodos: [
              { id: "Q", tipo: "inicial", etiqueta: "Q: Fecha es quincena o cobro", ciclo: 0 },
              { id: "R", tipo: "inicial", etiqueta: "R: Clima es soleado", ciclo: 0 },
              { id: "S", tipo: "inicial", etiqueta: "S: Reservas son grupos grandes", ciclo: 0 },
              { id: "R7", tipo: "regla", etiqueta: "R7", ciclo: 1 },
              { id: "T", tipo: "deducida", etiqueta: "T: Comportamiento es Alta Bebida y Baja Comida", ciclo: 1 },
              { id: "R8", tipo: "regla", etiqueta: "R8", ciclo: 2 },
              { id: "U", tipo: "accion", etiqueta: "U: Aumentar compra de destilados y snacks", ciclo: 2 },
              { id: "R9", tipo: "regla", etiqueta: "R9", ciclo: 3 },
              { id: "V", tipo: "accion", etiqueta: "V: Reducir compra de vegetales", ciclo: 3 },
            ],
            aristas: [
              { origen: "Q", destino: "R7", tipo: "premisa", ciclo: 1 },
              { origen: "R", destino: "R7", tipo: "premisa", ciclo: 1 },
              { origen: "S", destino: "R7", tipo: "premisa", ciclo: 1 },
              { origen: "R7", destino: "T", tipo: "conclusion", ciclo: 1 },
              { origen: "T", destino: "R8", tipo: "premisa", ciclo: 2 },
              { origen: "R8", destino: "U", tipo: "conclusion", ciclo: 2 },
              { origen: "T", destino: "R9", tipo: "premisa", ciclo: 3 },
              { origen: "R9", destino: "V", tipo: "conclusion", ciclo: 3 },
            ],
          },
          decisiones: { nodos: [], aristas: [] },
        },
      };
    }
    return { ...CONSULTA_FRIO_FAMILIA, consulta_id: Math.floor(Math.random() * 1000) + 100 };
  },

  consultarCaso: (numero: number): ResultadoConsulta => {
    if (numero === 2) return mocks.consultarHechos(["Q", "R", "S"]);
    if (numero === 3) return { ...CONSULTA_CRISIS };
    return { ...CONSULTA_FRIO_FAMILIA };
  },

  historial: (): Historial => HISTORIAL,
  estadisticas: (): Estadisticas => ESTADISTICAS,
  feedback: (_p: FeedbackRequest): FeedbackResponse => ({ estado: "ok" }),
  reglas: (): ReglaInfo[] => REGLAS,
  proposiciones: (): Proposiciones => PROPOSICIONES,
};
