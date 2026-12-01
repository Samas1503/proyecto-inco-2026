/**
 * Simulación del REPL `sbc` del backend (backend/motor_sbc/repl.py + cli.py).
 *
 * La API REST es stateless: este módulo mantiene el ESTADO del terminal en
 * el cliente (hechos acumulados, último resultado, cursor del replay paso a
 * paso), exactamente como `_Sesion` hace con el AgenteSBC en el REPL real.
 *
 * Todo el formateo replica cli.py: mismo ancho (70), mismos prefijos
 * (" -> Sugerencia", " !! ALERTA"), misma ayuda y mismos mensajes de error.
 * La salida se modela como líneas de segmentos coloreados (estilo ANSI),
 * que TerminalView renderiza en una ventana tipo terminal.
 */

import { api } from "./api";
import type {
  AristaGrafo,
  Grafo,
  PasoTraza,
  Proposiciones,
  ReglaInfo,
  ResultadoConsulta,
} from "./types";

// ---------------------------------------------------------------------------
// Líneas de salida (modelo ANSI: lista de segmentos con tono)
// ---------------------------------------------------------------------------

export type Tono =
  | "txt" // texto por defecto
  | "dim" // comentarios / meta
  | "prompt" // prompt "sbc> "
  | "cmd" // comando tecleado por el usuario
  | "teal" // deducciones, códigos, éxito
  | "gold" // decisiones / títulos de resumen
  | "pink" // alertas
  | "err" // errores
  | "green" // ✓ parseo
  | "vio" // referencias a reglas / DOT
  | "blue"; // misceláneo frío

export interface Seg {
  t: string;
  c?: Tono;
}

/** Una línea del scrollback = segmentos contiguos. */
export type Linea = Seg[];

export const seg = (t: string, c?: Tono): Seg => ({ t, c });
export const ln = (...segs: Seg[]): Linea => segs;
export const l = (t: string, c?: Tono): Linea => [{ t, c }];
export const VACIA: Linea = [{ t: "" }];

// ---------------------------------------------------------------------------
// Constantes del REPL real (repl.py)
// ---------------------------------------------------------------------------

const ANCHO = 70;
export const PROMPT = "sbc> ";

/** Casos formales (CASOS de agente.py): el terminal conoce el mapeo N→hechos. */
const CASOS: Record<number, { titulo: string; iniciales: string[] }> = {
  1: { titulo: "Caso 1: clima frío y público familiar", iniciales: ["M", "W"] },
  2: { titulo: "Caso 2: quincena, sol y grupos grandes", iniciales: ["Q", "R", "S"] },
  3: { titulo: "Caso 3: crisis un domingo por la tarde", iniciales: ["BC", "BF", "BG"] },
};

const SEP = "=".repeat(ANCHO);

export function lineasBanner(): Linea[] {
  return [
    l(SEP, "dim"),
    l(" SBC — Sistema Basado en Conocimiento de inventarios (InCo 2026)", "txt"),
    l(SEP, "dim"),
    ln(
      seg(" Escribí "),
      seg("'ayuda'", "teal"),
      seg(" para ver los comandos y "),
      seg("'salir'", "teal"),
      seg(" para terminar.")
    ),
    ln(
      seg(" (simulación web del REPL ", "dim"),
      seg("sbc", "dim"),
      seg(" — mismo motor, vía API)", "dim")
    ),
  ];
}

// Texto de ayuda: copia fiel de AYUDA en repl.py.
const AYUDA_REPL = `Comandos disponibles (no distingue mayúsculas ni tildes):
  caso N              Carga el caso formal N (1, 2 o 3); reinicia la memoria
  hechos X Y Z        Agrega proposiciones por código o alias (acumulativo;
                      también separadas por coma: hechos M,W frio)
  interactivo         Carga los hechos del día con preguntas guiadas
  consultar           Ejecuta el motor y muestra la traza y el resumen
  paso                Muestra el siguiente ciclo de la última consulta
  grafo [ruta]        Sin ruta: muestra el DOT de ambos grafos por pantalla.
                      Con ruta: exporta inferencia y decisiones (.dot; .png
                      o .svg si graphviz está instalado)
  decisiones          Cadena causal de cada decisión (grafo de decisiones)
  memoria             Proposiciones actuales en la memoria de trabajo
  porque RN           Explicación estática de la regla RN (p.ej.: porque R5)
  limpiar             Reinicia el agente (memoria y traza vacías)
  ayuda               Esta ayuda
  salir               Cierra el REPL`;

function lineasAyuda(): Linea[] {
  const out: Linea[] = AYUDA_REPL.split("\n").map((t) =>
    l(t, t.startsWith("  ") ? "txt" : "dim")
  );
  out.push(VACIA);
  out.push(l("Extras de la simulación web:", "dim"));
  out.push(
    ln(seg('  texto "frase"       '), seg("Consulta en lenguaje natural (= sbc --texto)", "dim"))
  );
  out.push(
    ln(
      seg("  sbc --caso N | --hechos X | --texto F ", "txt"),
      seg("forma CLI completa (--detalle, --paso-a-paso, --json)", "dim")
    )
  );
  out.push(
    ln(seg("  clear / Ctrl+L        "), seg("Limpia la pantalla (el estado se conserva)", "dim"))
  );
  return out;
}

// ---------------------------------------------------------------------------
// Tabla de aliases (FRASES de lenguaje.py: claves ya normalizadas)
// Permite `hechos M frio familia` y `--hechos fin de semana`.
// ---------------------------------------------------------------------------

const FRASES_ALIAS: Record<string, string> = {
  // contexto temporal
  "fin de semana": "A", finde: "A", "fin de semana largo": "A",
  domingo: "B", "es domingo": "B",
  "domingo por la tarde": "BF", "tarde del domingo": "BF",
  "domingo a la tarde": "BF", "domingo de tarde": "BF", "domingo tarde": "BF",
  // eventos
  partido: "E", boca: "E", river: "E", "boca river": "E",
  clasico: "E", superclasico: "E", "hay partido": "E",
  desfile: "I", "desfile 23": "I", "23 de agosto": "I",
  "competencia alta": "J", "mucha competencia": "J",
  "competencia esta alta": "J", "competencia es alta": "J",
  // clima y fecha
  frio: "M", fria: "M", "hace frio": "M", "dia frio": "M",
  "temperatura fria": "M", "esta frio": "M",
  quincena: "Q", cobro: "Q", cobraron: "Q", "fecha de cobro": "Q",
  "fin de mes": "Q", "fines de mes": "Q", "fin del mes": "Q",
  "recien cobrado": "Q", "cobro el sueldo": "Q", sueldo: "Q",
  "dia de pago": "Q", pago: "Q",
  soleado: "R", sol: "R", "hace sol": "R", "dia soleado": "R",
  calor: "R", "hace calor": "R",
  // clientes y reservas
  familia: "W", familias: "W", "vienen familias": "W",
  "familias con ninos": "W", "clientes familias": "W",
  joven: "Y", jovenes: "Y", "grupo de jovenes": "Y",
  "grupos grandes": "S", "grupo grande": "S", grupos: "S",
  "reservas grandes": "S", "reservas de grupos grandes": "S",
  // productos e insumos
  cerveza: "AA", cervezas: "AA",
  pizza: "AC", pizzas: "AC", prepizza: "AC", "pre-pizza": "AC",
  queso: "AC", jamon: "AC", "pizza y aderezos": "AC",
  "compra diaria": "AE",
  hielo: "AJ",
  bebida: "AO", bebidas: "AO", gaseosa: "AO", vino: "AO",
  "bebida blanca": "AO", "bebidas generales": "AO",
  "mercaderia nueva": "AQ", "llega mercaderia": "BA",
  "llego mercaderia": "BA", mercaderia: "BA",
  carne: "AU", carnes: "AU",
  "comanda de carne": "AY", "comanda carne": "AY",
  "pedido de carne": "AY", "entra comanda": "AY",
  "comida diaria": "AS",
  // operación
  "duena no esta": "AH", "no esta la duena": "AH",
  "la duena no esta": "AH", "ausente la duena": "AH",
  // crisis y stock
  falta: "BC", faltante: "BC", quiebre: "BC",
  "quiebre de stock": "BC", "quiebre stock": "BC", "sin stock": "BC",
  "me quede sin": "BC", "no tengo": "BC", critico: "BC",
  "momento critico": "BC", "falta insumo": "BC", "faltan insumos": "BC",
  "negocios abiertos": "BD", "cercanos abiertos": "BD",
  "negocios cercanos abiertos": "BD", "almacen abierto": "BD",
  "carnicerias cerradas": "BG", "carniceria cerrada": "BG",
  "cerradas las carnicerias": "BG", "carnicerias estan cerradas": "BG",
  "carne oscura": "BI", "color oscuro": "BI", "carne marron": "BI",
  "carne fea": "BI", "carne esta oscura": "BI", "carne esta marron": "BI",
  "carne se ve oscura": "BI", "carne esta fea": "BI",
  "se ve oscura": "BI", "esta oscura": "BI",
  "aumento carne": "BK", "aumenta carne": "BK", "subio la carne": "BK",
  "subio carne": "BK", "aumento el costo de carne": "BK",
  "aumento bebida": "BM", "aumenta bebida": "BM",
  "subio la bebida": "BM", "subio bebida": "BM",
};

// ---------------------------------------------------------------------------
// Sesión del terminal (equivalente a _Sesion de repl.py, pero remota)
// ---------------------------------------------------------------------------

export interface SesionTerm {
  /** Códigos declarados como hechos iniciales (acumulativos). */
  hechos: string[];
  /** Entradas que no resolvieron contra el diccionario. */
  noReconocidos: string[];
  /** Resultado de la última consulta (null si los hechos cambiaron). */
  resultado: ResultadoConsulta | null;
  /** Cursor del replay `paso`. */
  ciclo: number;
  /** Caso formal cargado (permite consultar vía POST /caso/{n}). */
  casoCargado: number | null;
}

export function nuevaSesion(): SesionTerm {
  return { hechos: [], noReconocidos: [], resultado: null, ciclo: 0, casoCargado: null };
}

function invalidar(sesion: SesionTerm) {
  sesion.resultado = null;
  sesion.ciclo = 0;
}

/** Contexto del terminal: diccionario y catálogo traídos de la API. */
export interface CtxTerm {
  props: Proposiciones | null;
  reglas: ReglaInfo[] | null;
}

// ---------------------------------------------------------------------------
// Utilidades de lenguaje (puertos de lenguaje.py / cli.py)
// ---------------------------------------------------------------------------

/** Minúsculas, sin tildes, espacios colapsados (normalizar de lenguaje.py). */
export function normalizar(texto: string): string {
  return texto
    .trim()
    .toLowerCase()
    .replace(/_/g, " ")
    .normalize("NFD")
    .replace(/\p{Mn}/gu, "")
    .replace(/\s+/g, " ");
}

const normalizarVerbo = (v: string) => normalizar(v);

/** resolver_codigo: código formal del diccionario o alias exacto. */
function resolverCodigo(entrada: string, dict: Proposiciones): string | null {
  const codigo = entrada.trim().toUpperCase();
  if (dict[codigo]) return codigo;
  return FRASES_ALIAS[normalizar(entrada)] ?? null;
}

/** Greedy de cli.py: agrupa palabras en la entrada más larga que resuelva. */
function greedyEntradas(palabras: string[], dict: Proposiciones): string[] {
  const entradas: string[] = [];
  let i = 0;
  while (i < palabras.length) {
    let matcheo = false;
    for (let j = palabras.length; j > i; j--) {
      const candidato = palabras.slice(i, j).join(" ");
      if (resolverCodigo(candidato, dict) !== null) {
        entradas.push(candidato);
        i = j;
        matcheo = true;
        break;
      }
    }
    if (!matcheo) {
      entradas.push(palabras[i]);
      i += 1;
    }
  }
  return entradas;
}

/** aplanar_entradas de cli.py: comas/punto y coma = barrera dura. */
export function aplanarEntradas(argumentos: string[], dict: Proposiciones): string[] {
  const entradas: string[] = [];
  let grupo: string[] = [];
  for (const token of argumentos) {
    token.split(/[,;]/).forEach((pieza, k) => {
      if (k > 0) {
        entradas.push(...greedyEntradas(grupo, dict));
        grupo = [];
      }
      grupo.push(...pieza.split(/\s+/).filter(Boolean));
    });
  }
  entradas.push(...greedyEntradas(grupo, dict));
  return entradas;
}

/** Tokeniza respetando comillas simples/dobles ("hace frío" = un token). */
export function tokenizarComando(linea: string): string[] {
  const tokens: string[] = [];
  const re = /"([^"]*)"|'([^']*)'|(\S+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(linea)) !== null) {
    tokens.push(m[1] ?? m[2] ?? m[3]);
  }
  return tokens;
}

const descripcion = (codigo: string, props: Proposiciones | null): string =>
  props?.[codigo]?.desc ?? codigo;

/** ref_regla de cli.py: número -> "R5", custom "C3" -> "C3". */
const refRegla = (paso: PasoTraza): string =>
  typeof paso.regla === "number" ? `R${paso.regla}` : String(paso.regla);

// ---------------------------------------------------------------------------
// Formateo estilo cli.py
// ---------------------------------------------------------------------------

/** lineas_paso: " -> Sugerencia:" verde-teal / " !! ALERTA" rosa. */
function segsPaso(paso: PasoTraza, detalle: boolean): Linea[] {
  const alerta = paso.tipo === "alerta";
  const lineas: Linea[] = [
    ln(
      seg(alerta ? " !! " : " -> ", alerta ? "pink" : "teal"),
      seg(alerta ? "ALERTA" : "Sugerencia", alerta ? "pink" : "teal"),
      seg(`: ${paso.conclusion ?? ""}`, alerta ? "pink" : "txt")
    ),
  ];
  if (paso.premisa) {
    let ref = `Regla ${(detalle && paso.etiqueta) || refRegla(paso)}`;
    if (detalle && paso.formal) ref += `: ${paso.formal}`;
    lineas.push(
      ln(seg("      porque ", "dim"), seg(`${paso.premisa} (${ref})`, "dim"))
    );
  }
  return lineas;
}

/** imprimir_parseo de cli.py (transparencia de la consulta en texto). */
function lineasParseo(parseo: NonNullable<ResultadoConsulta["parseo"]>, props: Proposiciones | null): Linea[] {
  const out: Linea[] = [VACIA, l("Interpretación de la consulta:", "txt")];
  if (!parseo.reconocidos.length && !parseo.negados.length) {
    out.push(
      l(
        "  (no se reconoció ningún hecho del dominio; probá mencionar clima, clientes, stock o eventos)",
        "dim"
      )
    );
  }
  for (const e of parseo.reconocidos) {
    out.push(
      ln(
        seg("  ✓ ", "green"),
        seg(e.codigo.padEnd(4), "teal"),
        seg(`${descripcion(e.codigo, props)}${e.implicado ? " (implicado)" : ""}   `),
        seg(`<- "${e.frase}"`, "dim")
      )
    );
  }
  for (const e of parseo.negados) {
    out.push(
      ln(
        seg("  ✗ ", "pink"),
        seg(e.codigo.padEnd(4), "pink"),
        seg(`${descripcion(e.codigo, props)}   `),
        seg(`<- "${e.frase}" (descartado por negación)`, "dim")
      )
    );
  }
  return out;
}

/** imprimir_resultado de cli.py adaptado al contrato de la API. */
export function lineasResultado(
  r: ResultadoConsulta,
  props: Proposiciones | null,
  opts: { titulo?: string; detalle?: boolean; pasoAPaso?: boolean } = {}
): Linea[] {
  const out: Linea[] = [];
  if (opts.titulo) {
    out.push(VACIA, l(SEP, "dim"), l(` ${opts.titulo}`, "txt"), l(SEP, "dim"));
  }
  if (r.no_reconocidos?.length) {
    out.push(
      VACIA,
      l(`[AVISO] No se reconocieron estas entradas: ${r.no_reconocidos.join(", ")}`, "gold")
    );
  }
  out.push(VACIA, l("Hechos iniciales:", "txt"));
  if (!r.iniciales.length) {
    out.push(l("  (memoria de trabajo sin proposiciones simbólicas)", "dim"));
  }
  for (const codigo of r.iniciales) {
    out.push(
      ln(seg("  - ", "dim"), seg(codigo, "teal"), seg(`: ${descripcion(codigo, props)}`))
    );
  }

  out.push(VACIA, l("Encadenamiento hacia adelante:", "txt"));
  if (!r.traza.length) {
    out.push(l("  (ninguna regla se disparó con los hechos ingresados)", "dim"));
  }
  r.traza.forEach((paso, i) => {
    if (opts.pasoAPaso) {
      out.push(VACIA, l(`Ciclo ${i + 1} — regla ${refRegla(paso)}`, "vio"));
    }
    out.push(...segsPaso(paso, !!opts.detalle));
  });

  // RESUMEN (imprimir_resumen)
  out.push(VACIA, l(SEP, "dim"), l(" RESUMEN DE DECISIONES DEL SISTEMA", "gold"), l(SEP, "dim"));
  if (!r.traza.length) {
    out.push(l(" Ninguna regla se disparó con los hechos ingresados.", "dim"));
  } else {
    r.traza.forEach((paso, i) => {
      const etiqueta = opts.detalle ? paso.etiqueta || refRegla(paso) : refRegla(paso);
      const alerta = paso.tipo === "alerta";
      out.push(
        ln(
          seg(` ${String(i + 1).padStart(2)}. `, "dim"),
          seg(`[${etiqueta.padEnd(10)}]`, "gold"),
          seg(` ${(alerta ? "ALERTA" : "").padEnd(6)} `, alerta ? "pink" : "dim"),
          seg(paso.conclusion ?? "", alerta ? "pink" : "txt")
        )
      );
    });
    if (r.deducidas.length) {
      out.push(
        VACIA,
        ln(seg(" Proposiciones deducidas: ", "dim"), seg(r.deducidas.join(", "), "teal"))
      );
    }
    out.push(l(` Reglas disparadas: ${r.traza.length}`, "dim"));
    if (r.tope_alcanzado) {
      out.push(l(" [AVISO] Se alcanzó el tope de disparos: posible bucle de reglas.", "gold"));
    }
  }

  // Preguntas del motor (metarazonamiento — solo existen vía API)
  if (r.preguntas_sugeridas?.length) {
    out.push(VACIA, l("Preguntas del motor:", "txt"));
    for (const p of r.preguntas_sugeridas) {
      out.push(
        ln(
          seg("  ? ", "gold"),
          seg(p.pregunta, "txt"),
          seg(`  (si es sí, habilitaría R${p.regla} — falta ${p.faltante})`, "dim")
        )
      );
    }
  }
  return out;
}

/** Bloque extra de alertas (las crisis merecen drama de terminal). */
function lineasAlertas(r: ResultadoConsulta): Linea[] {
  if (!r.alertas?.length) return [];
  const borde = "!".repeat(ANCHO);
  const out: Linea[] = [VACIA, l(borde, "pink"), l(" ALERTAS DEL SISTEMA", "pink"), l(borde, "pink")];
  for (const a of r.alertas) {
    out.push(
      ln(
        seg(`  !! [${refRegla(a)}] `, "pink"),
        seg(a.conclusion ?? "", "pink")
      )
    );
    if (a.premisa) out.push(l(`      porque ${a.premisa}`, "pink"));
  }
  return out;
}

// ---------------------------------------------------------------------------
// Grafo -> DOT (puerto de a_dot de grafos.py)
// ---------------------------------------------------------------------------

const COLOR_BORDE_TIPO: Record<string, string> = {
  inicial: "#2DD4BF",
  deducida: "#60A5FA",
  accion: "#FBBF24",
  regla: "#A78BFA",
};
const COLOR_BORDE_ALERTA = "#F43F5E";
const COLOR_RELLENO = "#1E1B33";
const COLOR_TEXTO = "#EDEBFF";
const COLOR_ARISTA = "#5B8DEF";
const COLOR_ARISTA_TEXTO = "#A9A3D8";

function aDot(grafo: Grafo, titulo: string): string[] {
  const nodos = grafo.nodos;
  const ids = new Set(nodos.map((n) => n.id));
  const aristas = grafo.aristas.filter((a) => ids.has(a.origen) && ids.has(a.destino));
  const lineas = [
    `digraph "${titulo}" {`,
    "  rankdir=LR;",
    '  graph [fontname="Helvetica", bgcolor="transparent"];',
    '  node [fontname="Helvetica", fontsize=10, shape=box, style="rounded,filled", margin="0.14,0.09"];',
    `  edge [fontname="Helvetica", fontsize=9, color="${COLOR_ARISTA}", fontcolor="${COLOR_ARISTA_TEXTO}", penwidth=2.0, arrowsize=0.8];`,
  ];
  for (const n of nodos) {
    let borde = COLOR_BORDE_TIPO[n.tipo] ?? "#8B85B8";
    if (n.tipo === "regla" && n.alerta) borde = COLOR_BORDE_ALERTA;
    let etiqueta = n.etiqueta.replace(/"/g, "'");
    if (n.tipo === "regla" && n.ciclo) etiqueta = `${etiqueta} (ciclo ${n.ciclo})`;
    lineas.push(
      `  "${n.id}" [fillcolor="${COLOR_RELLENO}", color="${borde}", fontcolor="${COLOR_TEXTO}", penwidth=1.4, label="${etiqueta}"];`
    );
  }
  for (const a of aristas) {
    const estilo = a.tipo === "or" ? "dashed" : "solid";
    const label = a.tipo === "conclusion" ? ` [label="${a.ciclo}", style=${estilo}]` : ` [style=${estilo}]`;
    lineas.push(`  "${a.origen}" -> "${a.destino}"${label};`);
  }
  lineas.push("}");
  return lineas;
}

// ---------------------------------------------------------------------------
// Comandos
// ---------------------------------------------------------------------------

interface Salida {
  lineas: Linea[];
  /** true: el comando pidió limpiar pantalla (clear / Ctrl+L). */
  limpiar?: boolean;
}

const ok = (lineas: Linea[]): Salida => ({ lineas });

function cmdCaso(sesion: SesionTerm, args: string[]): Salida {
  if (!args.length) return ok([l("Uso: caso N   (N = 1, 2 o 3)", "dim")]);
  const numero = Number.parseInt(args[0], 10);
  if (Number.isNaN(numero)) {
    return ok([l(`'${args[0]}' no es un número de caso válido.`, "err")]);
  }
  if (!(numero in CASOS)) {
    return ok([l(`Caso inválido: ${numero}. Disponibles: 1, 2, 3`, "err")]);
  }
  const caso = CASOS[numero];
  sesion.hechos = [...caso.iniciales];
  sesion.noReconocidos = [];
  sesion.casoCargado = numero;
  invalidar(sesion);
  return ok([l(caso.titulo, "txt"), l(`Hechos iniciales: ${sesion.hechos.join(", ")}`, "teal")]);
}

function cmdHechos(sesion: SesionTerm, args: string[], ctx: CtxTerm): Salida {
  if (!ctx.props) {
    return ok([
      l("[error] No se cargó el diccionario de proposiciones (¿API sin conexión?).", "err"),
      l("        Reintentá cuando el motor responda.", "dim"),
    ]);
  }
  const entradas = aplanarEntradas(args, ctx.props);
  if (!entradas.length) {
    return ok([l("Uso: hechos X Y Z   (códigos o alias: hechos M frio familia)", "dim")]);
  }
  const cargados: string[] = [];
  const nuevosNoRec: string[] = [];
  for (const entrada of entradas) {
    if (!entrada.trim()) continue;
    const codigo = resolverCodigo(entrada, ctx.props);
    if (codigo === null) {
      if (!sesion.noReconocidos.includes(entrada)) {
        sesion.noReconocidos.push(entrada);
        nuevosNoRec.push(entrada);
      }
      continue;
    }
    if (sesion.hechos.includes(codigo)) continue;
    sesion.hechos.push(codigo);
    cargados.push(codigo);
  }
  sesion.casoCargado = null;
  invalidar(sesion);
  const out: Linea[] = [];
  if (cargados.length) {
    out.push(ln(seg("Cargadas: ", "dim"), seg(cargados.join(", "), "teal")));
  }
  if (nuevosNoRec.length) {
    out.push(ln(seg("No reconocidas: ", "dim"), seg(nuevosNoRec.join(", "), "pink")));
  }
  if (!cargados.length && !nuevosNoRec.length) out.push(l("Nada para cargar.", "dim"));
  return ok(out);
}

async function asegurarConsulta(sesion: SesionTerm): Promise<ResultadoConsulta | null> {
  if (sesion.resultado) return sesion.resultado;
  if (!sesion.hechos.length) {
    return null;
  }
  sesion.resultado = sesion.casoCargado
    ? await api.consultarCaso(sesion.casoCargado)
    : await api.consultarHechos(sesion.hechos);
  sesion.ciclo = 0;
  return sesion.resultado;
}

const SIN_HECHOS =
  "No hay hechos cargados: usá 'caso', 'hechos' o 'texto' antes de consultar.";

async function cmdConsultar(sesion: SesionTerm, ctx: CtxTerm): Promise<Salida> {
  const r = await asegurarConsulta(sesion);
  if (!r) return ok([l(SIN_HECHOS, "dim")]);
  const titulo = sesion.casoCargado
    ? CASOS[sesion.casoCargado].titulo
    : "Consulta con hechos del usuario";
  return ok([...lineasResultado(r, ctx.props, { titulo }), ...lineasAlertas(r)]);
}

async function cmdTexto(sesion: SesionTerm, args: string[], ctx: CtxTerm): Promise<Salida> {
  const texto = args.join(" ").trim();
  if (!texto) {
    return ok([l('Uso: texto "frase"   (consulta en lenguaje natural)', "dim")]);
  }
  const r = await api.consultarTexto(texto);
  sesion.hechos = [...(r.iniciales ?? [])];
  sesion.noReconocidos = [...(r.no_reconocidos ?? [])];
  sesion.casoCargado = null;
  sesion.resultado = r;
  sesion.ciclo = 0;
  const out: Linea[] = [];
  if (r.parseo) out.push(...lineasParseo(r.parseo, ctx.props));
  out.push(...lineasResultado(r, ctx.props, { titulo: `Consulta en lenguaje natural: "${texto}"` }));
  out.push(...lineasAlertas(r));
  return ok(out);
}

async function cmdPaso(sesion: SesionTerm): Promise<Salida> {
  const r = await asegurarConsulta(sesion);
  if (!r) return ok([l(SIN_HECHOS, "dim")]);
  if (!r.traza.length) return ok([l("La última consulta no disparó reglas: fin.", "dim")]);
  if (sesion.ciclo >= r.traza.length) {
    return ok([l("fin de la inferencia — no quedan más ciclos.", "dim")]);
  }
  const paso = r.traza[sesion.ciclo];
  const out: Linea[] = [
    VACIA,
    l(`Ciclo ${sesion.ciclo + 1} — regla ${refRegla(paso)}`, "vio"),
    ...segsPaso(paso, true),
  ];
  sesion.ciclo += 1;
  if (sesion.ciclo >= r.traza.length) out.push(l("   (fin de la inferencia)", "dim"));
  return ok(out);
}

function cmdDecisiones(sesion: SesionTerm): Salida {
  const r = sesion.resultado;
  if (!r) return ok([l("Primero ejecutá una consulta ('consultar', 'texto' o 'sbc --…').", "dim")]);
  const grafo = r.grafos?.decisiones;
  if (!grafo) {
    return ok([l("[AVISO] La última consulta no devolvió el grafo de decisiones.", "gold")]);
  }
  const acciones = grafo.nodos.filter((n) => n.tipo === "accion");
  if (!acciones.length) {
    return ok([l("No se dedujeron acciones: el grafo de decisiones está vacío.", "dim")]);
  }
  const nodos = new Map(grafo.nodos.map((n) => [n.id, n]));
  const porDestino = new Map<string, AristaGrafo[]>();
  for (const a of grafo.aristas) {
    const lista = porDestino.get(a.destino) ?? [];
    lista.push(a);
    porDestino.set(a.destino, lista);
  }
  const explicaciones = new Map<string, PasoTraza>();
  for (const p of r.traza) {
    if (typeof p.regla === "number") explicaciones.set(`R${p.regla}`, p);
    else explicaciones.set(`C${String(p.regla).replace(/^C/, "")}`, p);
  }
  const out: Linea[] = [VACIA, l("Decisiones (cadena causal hacia cada acción):", "txt")];
  const cadena = (nodoId: string, nivel: number, visitados: Set<string>) => {
    const nodo = nodos.get(nodoId);
    if (!nodo) return;
    const segs: Seg[] = [seg(`${"    ".repeat(nivel)}<- ${nodo.etiqueta}`)];
    if (nodo.tipo === "inicial") segs.push(seg("  (hecho inicial)", "dim"));
    else if (nodo.tipo === "regla") {
      const paso = explicaciones.get(nodoId);
      if (paso?.premisa) segs.push(seg(`  — porque ${paso.premisa}`, "dim"));
      if (nodo.alerta) segs.push(seg("  [ALERTA]", "pink"));
    }
    out.push(segs);
    if (visitados.has(nodoId)) return;
    visitados.add(nodoId);
    for (const a of porDestino.get(nodoId) ?? []) cadena(a.origen, nivel + 1, visitados);
  };
  for (const accion of acciones) {
    out.push(ln(seg("  "), seg(accion.etiqueta, "gold")));
    for (const a of porDestino.get(accion.id) ?? []) cadena(a.origen, 1, new Set());
  }
  return ok(out);
}

function cmdGrafo(sesion: SesionTerm, args: string[]): Salida {
  const r = sesion.resultado;
  if (!r) return ok([l("Primero ejecutá una consulta ('consultar', 'texto' o 'sbc --…').", "dim")]);
  if (!r.grafos) {
    return ok([l("[AVISO] La última consulta no devolvió grafos.", "gold")]);
  }
  const out: Linea[] = [];
  if (args.length) {
    out.push(
      l(
        `[AVISO] La simulación web no escribe archivos ('${args[0]}'): se muestra el DOT por pantalla.`,
        "gold"
      )
    );
  }
  out.push(VACIA);
  for (const linea of aDot(r.grafos.inferencia, "Grafo de inferencia")) out.push(l(linea, "vio"));
  out.push(VACIA);
  for (const linea of aDot(r.grafos.decisiones, "Grafo de decisiones")) out.push(l(linea, "vio"));
  return ok(out);
}

function cmdMemoria(sesion: SesionTerm, ctx: CtxTerm): Salida {
  const codigos = sesion.resultado?.memoria ?? sesion.hechos;
  if (!codigos.length) return ok([l("Memoria de trabajo vacía.", "dim")]);
  const iniciales = new Set(sesion.resultado?.iniciales ?? sesion.hechos);
  const out: Linea[] = [VACIA, l(`Proposiciones en memoria (${codigos.length}):`, "txt")];
  for (const codigo of codigos) {
    const origen = iniciales.has(codigo) ? "inicial" : "deducida";
    out.push(
      ln(
        seg(`  ${codigo.padEnd(3)} `, "teal"),
        seg(`${descripcion(codigo, ctx.props)}  `),
        seg(`[${origen}]`, "dim")
      )
    );
  }
  if (sesion.noReconocidos.length) {
    out.push(
      ln(
        seg("Entradas no reconocidas pendientes: ", "dim"),
        seg(sesion.noReconocidos.join(", "), "pink")
      )
    );
  }
  return ok(out);
}

function cmdPorque(args: string[], ctx: CtxTerm): Salida {
  if (!args.length) return ok([l("Uso: porque RN   (p.ej.: porque R5 o porque 27)", "dim")]);
  const numero = Number.parseInt(args[0].toUpperCase().replace(/^R/, ""), 10);
  const info = Number.isNaN(numero)
    ? undefined
    : ctx.reglas?.find((r) => r.numero === numero);
  if (!info) {
    if (!ctx.reglas) {
      return ok([l("[error] No se cargó el catálogo de reglas (¿API sin conexión?).", "err")]);
    }
    return ok([l(`No encontré la regla '${args[0]}' en el catálogo.`, "err")]);
  }
  const tipo = info.tipo || "sugerencia";
  const out: Linea[] = [
    VACIA,
    ln(seg(`Regla R${info.numero}`, "vio"), seg(` — tipo: ${tipo}`, "dim")),
  ];
  if (info.formal) out.push(ln(seg("  Forma lógica: ", "dim"), seg(info.formal, "teal")));
  if (info.premisa) out.push(ln(seg("  Premisa:      ", "dim"), seg(info.premisa)));
  if (info.conclusion) out.push(ln(seg("  Conclusión:   ", "dim"), seg(info.conclusion)));
  if (info.deduce?.length) {
    out.push(ln(seg("  Deduce:       ", "dim"), seg(info.deduce.join(", "), "teal")));
  }
  return ok(out);
}

function cmdLimpiar(sesion: SesionTerm): Salida {
  Object.assign(sesion, nuevaSesion());
  return ok([l("Memoria reiniciada: el agente quedó como recién creado.", "teal")]);
}

const NO_INTERACTIVO: Linea[] = [
  l("'interactivo' no existe en la simulación web: la carga guiada con preguntas", "dim"),
  ln(
    seg("vive en la CLI real (", "dim"),
    seg("sbc --interactivo", "vio"),
    seg("). Acá usá 'caso', 'hechos' o 'texto'.", "dim")
  ),
];

const SALIDA_CHISTE: Linea[] = [
  l("exit: sistema operativo no encontrado. Bah — esto es una simulación web:", "txt"),
  ln(
    seg("no hay proceso que cerrar. Probá ", "txt"),
    seg("'limpiar'", "teal"),
    seg(" para reiniciar el agente (o cerrá la pestaña, que ya es otro REPL).", "txt")
  ),
];

// ---------------------------------------------------------------------------
// Forma CLI: `sbc --caso 1`, `sbc --hechos M,W`, `sbc --texto "..."`
// ---------------------------------------------------------------------------

const USO_SBC =
  "uso: sbc [--caso N | --hechos X [X...] | --interactivo | --texto FRASE] " +
  "[--json] [--paso-a-paso] [--grafo RUTA] [--detalle]";

async function ejecutarSbc(
  sesion: SesionTerm,
  tokens: string[],
  ctx: CtxTerm
): Promise<Salida> {
  if (!tokens.length) {
    return ok([
      l("[sbc] Ya estás dentro del REPL (versión web simulada). Escribí 'ayuda'.", "dim"),
    ]);
  }
  let caso: number | null = null;
  let texto: string | null = null;
  let interactivo = false;
  const hechosTokens: string[] = [];
  let json = false;
  let pasoAPaso = false;
  let detalle = false;
  let grafoRuta: string | null = null;
  let error: string | null = null;

  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    if (t === "--caso") {
      const v = tokens[++i];
      const n = v === undefined ? NaN : Number.parseInt(v, 10);
      if (Number.isNaN(n) || !(n in CASOS)) {
        error = `sbc: error: argumento --caso: opción inválida: '${v ?? "(falta)"}' (elegir entre 1, 2, 3)`;
        break;
      }
      caso = n;
    } else if (t === "--hechos") {
      if (i + 1 >= tokens.length || tokens[i + 1].startsWith("--")) {
        error = "sbc: error: argumento --hechos: se esperaba al menos un valor";
        break;
      }
      while (i + 1 < tokens.length && !tokens[i + 1].startsWith("--")) {
        hechosTokens.push(tokens[++i]);
      }
    } else if (t === "--texto") {
      const v = tokens[++i];
      if (v === undefined) {
        error = "sbc: error: argumento --texto: se esperaba un valor";
        break;
      }
      texto = v;
    } else if (t === "--interactivo") {
      interactivo = true;
    } else if (t === "--json") {
      json = true;
    } else if (t === "--paso-a-paso") {
      pasoAPaso = true;
    } else if (t === "--detalle") {
      detalle = true;
    } else if (t === "--grafo" || t === "--grafo-decisiones") {
      const v = tokens[++i];
      if (v === undefined) {
        error = `sbc: error: argumento ${t}: se esperaba una ruta`;
        break;
      }
      grafoRuta = v;
    } else {
      error = `sbc: error: argumentos no reconocidos: ${t}`;
      break;
    }
  }
  if (error) return ok([l(USO_SBC, "dim"), l(error, "err")]);

  const fuentes = [caso !== null, texto !== null, interactivo, hechosTokens.length > 0].filter(
    Boolean
  ).length;
  if (fuentes > 1) {
    return ok([
      l(USO_SBC, "dim"),
      l("sbc: error: --caso, --hechos, --interactivo y --texto son mutuamente excluyentes", "err"),
    ]);
  }
  if (fuentes === 0) {
    return ok([
      l(
        "[sbc] Sin fuente de hechos se abre el REPL (los flags de salida no aplican ahí).",
        "dim"
      ),
      l("      Y bueno… ya estás en el REPL. Escribí 'ayuda'.", "dim"),
    ]);
  }
  if (interactivo) return ok(NO_INTERACTIVO);

  // Carga de la fuente (equivalente a _cargar_fuente + agente.consultar()).
  let r: ResultadoConsulta;
  let titulo: string;
  const out: Linea[] = [];
  try {
    if (caso !== null) {
      sesion.hechos = [...CASOS[caso].iniciales];
      sesion.noReconocidos = [];
      sesion.casoCargado = caso;
      r = await api.consultarCaso(caso);
      titulo = CASOS[caso].titulo;
    } else if (texto !== null) {
      r = await api.consultarTexto(texto);
      sesion.hechos = [...(r.iniciales ?? [])];
      sesion.casoCargado = null;
      titulo = `Consulta en lenguaje natural: "${texto}"`;
      if (!json && r.parseo) out.push(...lineasParseo(r.parseo, ctx.props));
    } else {
      if (!ctx.props) {
        return ok([l("[error] No se cargó el diccionario de proposiciones.", "err")]);
      }
      const entradas = aplanarEntradas(hechosTokens, ctx.props);
      const resueltos: string[] = [];
      const noRec: string[] = [];
      for (const e of entradas) {
        const c = resolverCodigo(e, ctx.props);
        if (c === null) noRec.push(e);
        else if (!resueltos.includes(c)) resueltos.push(c);
      }
      sesion.hechos = resueltos;
      sesion.noReconocidos = noRec;
      sesion.casoCargado = null;
      if (!resueltos.length) {
        // Sin hechos válidos la API rechazaría la consulta: el REPL real
        // muestra lo no reconocido y sigue sin consultar.
        const salida: Linea[] = noRec.length
          ? [ln(seg("No reconocidas: ", "dim"), seg(noRec.join(", "), "pink"))]
          : [l("Nada para cargar.", "dim")];
        return ok(salida);
      }
      r = await api.consultarHechos(resueltos);
      if (noRec.length && !r.no_reconocidos?.length) r.no_reconocidos = noRec;
      titulo = "Consulta con hechos del usuario";
    }
  } catch (e) {
    return ok([l(`[error] ${(e as Error).message}`, "err")]);
  }
  sesion.resultado = r;
  sesion.ciclo = 0;

  if (json) {
    out.push(...JSON.stringify(r, null, 2).split("\n").map((x) => l(x, "dim")));
  } else {
    out.push(...lineasResultado(r, ctx.props, { titulo, detalle, pasoAPaso }));
    out.push(...lineasAlertas(r));
  }
  if (grafoRuta) {
    out.push(
      VACIA,
      l(
        `[AVISO] La simulación web no escribe archivos ('${grafoRuta}'): DOT por pantalla.`,
        "gold"
      )
    );
    if (r.grafos) {
      out.push(VACIA);
      for (const linea of aDot(r.grafos.inferencia, "Grafo de inferencia")) out.push(l(linea, "vio"));
    }
  }
  return ok(out);
}

// ---------------------------------------------------------------------------
// Dispatcher (puerto de ejecutar_comando + COMANDOS de repl.py)
// ---------------------------------------------------------------------------

export async function ejecutarComando(
  sesion: SesionTerm,
  linea: string,
  ctx: CtxTerm
): Promise<Salida> {
  const tokens = tokenizarComando(linea);
  if (!tokens.length) return ok([]);
  const verbo = normalizarVerbo(tokens[0]);
  const args = tokens.slice(1);

  // Forma CLI completa.
  if (verbo === "sbc") return ejecutarSbc(sesion, args, ctx);

  try {
    switch (verbo) {
      case "caso":
        return cmdCaso(sesion, args);
      case "hechos":
      case "hecho":
        return cmdHechos(sesion, args, ctx);
      case "texto":
        return await cmdTexto(sesion, args, ctx);
      case "interactivo":
        return ok(NO_INTERACTIVO);
      case "consultar":
      case "consulta":
      case "correr":
      case "run":
        return await cmdConsultar(sesion, ctx);
      case "paso":
        return await cmdPaso(sesion);
      case "grafo":
      case "grafos":
        return cmdGrafo(sesion, args);
      case "decisiones":
        return cmdDecisiones(sesion);
      case "memoria":
        return cmdMemoria(sesion, ctx);
      case "porque":
        return cmdPorque(args, ctx);
      case "limpiar":
      case "reiniciar":
      case "reset":
        return cmdLimpiar(sesion);
      case "ayuda":
      case "help":
      case "?":
        return ok(lineasAyuda());
      case "salir":
      case "exit":
      case "quit":
        return ok(SALIDA_CHISTE);
      case "clear":
      case "cls":
        return { lineas: [], limpiar: true };
      default:
        return ok([
          ln(
            seg(`Comando no reconocido: '${tokens[0]}'. `, "err"),
            seg("Escribí 'ayuda' para ver la lista.", "dim")
          ),
        ]);
    }
  } catch (e) {
    // Un comando roto no tira el REPL (igual que el bucle real).
    return ok([l(`[error] ${(e as Error).message}`, "err")]);
  }
}
