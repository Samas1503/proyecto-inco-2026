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
  regla: number;
  etiqueta: string; // p. ej. "R_E / R5"
  premisa: string;
  conclusion: string;
  formal: string; // "M → N"
  tipo: "sugerencia" | "alerta" | string;
  deduce: string[]; // códigos concluidos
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
  reglas_disparadas: number[];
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
  reglas: number[];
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
