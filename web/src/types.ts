/**
 * Tipos del contrato de la API del motor SBC (backend/motor_sbc/api.py).
 * Mantener sincronizado con los modelos Pydantic del backend.
 */

// ---------------------------------------------------------------------------
// GET /salud
// ---------------------------------------------------------------------------
export interface Salud {
  estado: string; // "ok"
  motor: string; // "MotorCompleto"
  reglas: number; // 30
  version: string;
}

// ---------------------------------------------------------------------------
// POST /consultar
// ---------------------------------------------------------------------------
export interface PasoTraza {
  // Reglas base: número (1..30). Reglas custom: string "C<id>" (p. ej. "C3")
  // con custom:true y etiqueta "R_C3". Todo render debe degradar bien ante ambos.
  regla: number | string;
  etiqueta: string; // p. ej. "R_E / R5" o "R_C3"
  premisa: string;
  conclusion: string;
  formal: string; // "M → N"
  tipo: "sugerencia" | "alerta" | string;
  deduce: string[]; // códigos concluidos
  custom?: boolean; // true si el paso disparó una regla del usuario
}

export interface Reconocido {
  codigo: string;
  frase: string;
  posicion?: number;
  implicado?: boolean;
}

export interface Negado {
  codigo: string;
  frase: string;
  posicion?: number;
}

export interface Parseo {
  codigos: string[];
  reconocidos: Reconocido[];
  negados: Negado[];
}

export interface PreguntaSugerida {
  regla: number;
  faltante: string; // código de la proposición faltante
  descripcion_faltante: string;
  presentes: string[];
  pregunta: string; // "¿hay reservas de grupos grandes?"
}

export interface StatsRegla {
  disparos: number;
  aplicadas: number;
  exitos: number;
  fracasos: number;
  certeza: number | null;
}

export interface NodoGrafo {
  id: string;
  tipo: "inicial" | "regla" | "deducida" | "accion" | string;
  etiqueta: string;
  ciclo: number;
  alerta?: boolean;
}

export interface AristaGrafo {
  origen: string;
  destino: string;
  tipo: "premisa" | "conclusion" | "or" | string;
  ciclo: number;
}

export interface Grafo {
  nodos: NodoGrafo[];
  aristas: AristaGrafo[];
}

export interface Grafos {
  inferencia: Grafo;
  decisiones: Grafo;
}

export interface ResultadoConsulta {
  iniciales: string[];
  no_reconocidos?: string[];
  memoria?: string[];
  deducidas: string[];
  traza: PasoTraza[];
  reglas_disparadas: (number | string)[]; // números (base) y/o "C<id>" (custom)
  alertas: PasoTraza[];
  disparos?: number;
  tope_alcanzado?: boolean;
  parseo?: Parseo;
  preguntas_sugeridas?: PreguntaSugerida[];
  certezas?: Record<string, StatsRegla>;
  consulta_id?: number;
  grafos?: Grafos;
}

// ---------------------------------------------------------------------------
// GET /historial?limite=N
// ---------------------------------------------------------------------------
export interface ConsultaHistorial {
  id: number;
  ts: number; // epoch seconds
  fuente: string; // "texto" | "hechos" | "caso" ...
  texto: string;
  iniciales: string[];
  reglas: (number | string)[]; // números (base) y/o "C<id>" (custom)
}

export interface Historial {
  consultas: ConsultaHistorial[];
}

// ---------------------------------------------------------------------------
// GET /estadisticas
// ---------------------------------------------------------------------------
export interface Estadisticas {
  reglas: Record<string, StatsRegla>;
  total_consultas: number;
}

// ---------------------------------------------------------------------------
// POST /feedback
// ---------------------------------------------------------------------------
export interface FeedbackRequest {
  regla: number;
  aplicada: boolean;
  funciono: boolean | null;
  nota: string;
  consulta_id: number | null;
}

export interface FeedbackResponse {
  estado: string; // "ok"
}

// ---------------------------------------------------------------------------
// GET /reglas  y  GET /proposiciones
// ---------------------------------------------------------------------------
export interface ReglaInfo {
  numero: number;
  premisa: string;
  conclusion: string;
  formal: string;
  tipo: "sugerencia" | "alerta" | string;
  deduce: string[];
}

export interface ProposicionInfo {
  desc: string;
  categoria: string;
  ranura?: string;
  valor?: unknown;
}

export type Proposiciones = Record<string, ProposicionInfo>;

// ---------------------------------------------------------------------------
// Reglas custom del usuario: POST /reglas/validar, POST /reglas,
// GET /reglas/custom, DELETE /reglas/custom/{id}
// ---------------------------------------------------------------------------

/** Body compartido de POST /reglas/validar y POST /reglas. */
export interface ReglaNueva {
  antecedentes: string[]; // códigos de proposición (AND)
  consecuentes: string[]; // códigos de proposición
  descripcion: string;
  salience: number; // default 0
}

export type TipoContradiccion =
  | "insatisfacible"
  | "oposicion_directa"
  | "conflicto_acciones"
  | "ciclo"
  | string;

export interface Contradiccion {
  tipo: TipoContradiccion;
  regla: number | null; // regla base involucrada, si aplica
  explicacion: string;
}

export type TipoSolapamiento =
  | "identica"
  | "subsumida"
  | "subsume"
  | "mismo_consecuente"
  | string;

export interface Solapamiento {
  tipo: TipoSolapamiento;
  regla: number; // regla base que se solapa
  explicacion: string;
}

export type VeredictoImpacto =
  | "mejora"
  | "empeora"
  | "neutro"
  | "mixto"
  | "invalida"
  | string;

export interface ImpactoRegla {
  veredicto: VeredictoImpacto;
  resumen: string; // texto corto en español
  escenarios_simulados: number;
  decisiones_antes: number;
  decisiones_despues: number;
  conflictos_antes: number;
  conflictos_despues: number;
  escenarios_nuevos_con_decision: number;
  habilita_reglas: number[]; // reglas base que ahora pueden disparar
  nunca_dispara: boolean;
  razones: string[];
}

export interface ValidacionRegla {
  valida: boolean;
  errores: string[]; // errores duros (bloquean el guardado)
  contradicciones: Contradiccion[];
  solapamientos: Solapamiento[];
  impacto: ImpactoRegla;
}

/** Regla del usuario persistida en la base (GET /reglas/custom). */
export interface ReglaCustom {
  id: number;
  antecedentes: string[];
  consecuentes: string[];
  descripcion: string;
  salience: number;
  ts: number; // epoch seconds
  activa: boolean;
}

export interface ReglasCustom {
  reglas: ReglaCustom[];
}

/** Respuesta 201 de POST /reglas. */
export interface ReglaCreada {
  id: number;
  validacion: ValidacionRegla;
}

// ---------------------------------------------------------------------------
// Estado del chat (solo frontend)
// ---------------------------------------------------------------------------
export interface MensajeUsuario {
  rol: "usuario";
  id: string;
  texto: string;
  ts: number;
}

export interface MensajeAgente {
  rol: "agente";
  id: string;
  ts: number;
  resultado?: ResultadoConsulta;
  error?: string;
  cargando?: boolean;
}

export type Mensaje = MensajeUsuario | MensajeAgente;
