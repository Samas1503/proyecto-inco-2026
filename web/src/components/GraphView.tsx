/**
 * Grafo de inferencia/decisiones renderizado con SVG propio, estilo
 * "node-editor" oscuro (como el streamlit-agraph del frontend anterior):
 * nodos tarjeta con borde coloreado por tipo, aristas bezier azul #5B8DEF.
 *
 * Layout: capas por camino más largo desde los hechos iniciales
 * (iniciales=capa 0, regla = max(premisas)+1, conclusión = regla+1).
 * En contenedores anchos fluye izquierda→derecha con columnas centradas.
 * En contenedores angostos (< V_UMBRAL) donde el layout horizontal no
 * entra, fluye arriba→abajo: cada capa es una grilla de columnas que se
 * ajusta al ancho y el grafo se recorre con el scroll vertical natural
 * del contenedor (portrait-friendly).
 */

import { useEffect, useMemo, useRef, useState } from "react";
import type { AristaGrafo, Grafo, Grafos, NodoGrafo } from "../types";

const ANCHO = 168;
const ALTO = 46;
const GAP_X = 84;
const GAP_Y = 22;
const PAD = 18;

// --- layout vertical (contenedores angostos) ---
const V_UMBRAL = 560;   // por debajo de este ancho de contenedor se evalúa rotar
const V_PAD = 14;       // margen del lienzo
const V_GAP_COL = 14;   // entre columnas de una capa
const V_GAP_FILA = 14;  // entre filas de una capa
const V_GAP_CAPA = 34;  // entre capas (capa = nivel de inferencia)
const V_MIN_NODO = 116; // ancho mínimo legible de un nodo
const V_MAX_NODO = 240; // no estirar nodos de más aunque haya aire

const COLOR_TIPO: Record<string, string> = {
  inicial: "#2DD4BF",
  deducida: "#60A5FA",
  accion: "#FBBF24",
  regla: "#A78BFA",
  regla_custom: "#E879F9", // fuchsia: distintiva frente al violeta de reglas base
};
const COLOR_ALERTA = "#F43F5E";
const COLOR_CUSTOM = "#E879F9";
const COLOR_ARISTA = "#5B8DEF";
const RELLENO = "#1A1F2B";

interface Posicionado {
  nodo: NodoGrafo;
  x: number;
  y: number;
  w: number;
}

interface Layout {
  pos: Map<string, Posicionado>;
  w: number;
  h: number;
  vertical: boolean;
}

/** Asigna capa por camino más largo y agrupa nodos por capa (orden de llegada). */
function calcularCapas(grafo: Grafo): Map<number, NodoGrafo[]> {
  const capas = new Map<string, number>();
  for (const n of grafo.nodos) capas.set(n.id, n.tipo === "inicial" ? 0 : -1);

  // Relajación sobre las aristas (DAG por construcción del backend).
  for (let i = 0; i < grafo.nodos.length + 2; i++) {
    let cambio = false;
    for (const a of grafo.aristas) {
      const lo = capas.get(a.origen);
      if (lo === undefined || lo < 0) continue;
      const actual = capas.get(a.destino) ?? -1;
      if (lo + 1 > actual) {
        capas.set(a.destino, lo + 1);
        cambio = true;
      }
    }
    if (!cambio) break;
  }
  for (const n of grafo.nodos) if ((capas.get(n.id) ?? -1) < 0) capas.set(n.id, 0);

  const porCapa = new Map<number, NodoGrafo[]>();
  for (const n of grafo.nodos) {
    const c = capas.get(n.id) ?? 0;
    if (!porCapa.has(c)) porCapa.set(c, []);
    porCapa.get(c)!.push(n);
  }
  return porCapa;
}

/** Flujo izquierda→derecha: capas = columnas centradas verticalmente. */
function layoutGrafo(grafo: Grafo): Layout {
  const porCapa = calcularCapas(grafo);
  const maxCapa = Math.max(0, ...porCapa.keys());

  const maxFilas = Math.max(1, ...[...porCapa.values()].map((v) => v.length));
  const altoTotal = PAD * 2 + maxFilas * ALTO + (maxFilas - 1) * GAP_Y;
  const anchoTotal = PAD * 2 + (maxCapa + 1) * ANCHO + maxCapa * GAP_X;

  const pos = new Map<string, Posicionado>();
  for (const [capa, nodos] of porCapa) {
    const altoColumna = nodos.length * ALTO + (nodos.length - 1) * GAP_Y;
    const y0 = PAD + (altoTotal - PAD * 2 - altoColumna) / 2;
    nodos.forEach((nodo, i) => {
      pos.set(nodo.id, {
        nodo,
        x: PAD + capa * (ANCHO + GAP_X),
        y: y0 + i * (ALTO + GAP_Y),
        w: ANCHO,
      });
    });
  }
  return { pos, w: anchoTotal, h: altoTotal, vertical: false };
}

/**
 * Flujo arriba→abajo: cada capa es una grilla de `cols` columnas ajustada
 * al ancho disponible (filas incompletas centradas); las capas se apilan
 * con un separador mayor. El ancho resultante es exactamente el del
 * contenedor: nada se recorta ni pide scroll horizontal.
 */
function layoutVertical(grafo: Grafo, ancho: number): Layout {
  const capasOrd = [...calcularCapas(grafo).entries()].sort((a, b) => a[0] - b[0]);

  const util = Math.max(96, ancho - V_PAD * 2);
  const cols = Math.max(1, Math.floor((util + V_GAP_COL) / (V_MIN_NODO + V_GAP_COL)));
  const nw = Math.min(V_MAX_NODO, (util - (cols - 1) * V_GAP_COL) / cols);

  const pos = new Map<string, Posicionado>();
  let y = V_PAD;
  for (const [, nodos] of capasOrd) {
    const filas = Math.ceil(nodos.length / cols);
    for (let f = 0; f < filas; f++) {
      const enFila = Math.min(cols, nodos.length - f * cols);
      const anchoFila = enFila * nw + (enFila - 1) * V_GAP_COL;
      const x0 = V_PAD + (util - anchoFila) / 2;
      for (let c = 0; c < enFila; c++) {
        const nodo = nodos[f * cols + c];
        pos.set(nodo.id, {
          nodo,
          x: x0 + c * (nw + V_GAP_COL),
          y: y + f * (ALTO + V_GAP_FILA),
          w: nw,
        });
      }
    }
    y += filas * ALTO + (filas - 1) * V_GAP_FILA + V_GAP_CAPA;
  }
  return { pos, w: ancho, h: y - V_GAP_CAPA + V_PAD, vertical: true };
}

/**
 * Índice de cada arista entre las salientes de su origen y las entrantes
 * de su destino: reparte los puntos de anclaje a lo ancho del nodo para
 * que aristas paralelas no se superpongan (modo vertical).
 */
function puertos(aristas: AristaGrafo[]) {
  const totSal = new Map<string, number>();
  const totEnt = new Map<string, number>();
  for (const a of aristas) {
    totSal.set(a.origen, (totSal.get(a.origen) ?? 0) + 1);
    totEnt.set(a.destino, (totEnt.get(a.destino) ?? 0) + 1);
  }
  const sal = new Map<string, number>();
  const ent = new Map<string, number>();
  return aristas.map((a) => {
    const i = sal.get(a.origen) ?? 0;
    const j = ent.get(a.destino) ?? 0;
    sal.set(a.origen, i + 1);
    ent.set(a.destino, j + 1);
    return {
      saliente: (i + 1) / ((totSal.get(a.origen) ?? 1) + 1),
      entrante: (j + 1) / ((totEnt.get(a.destino) ?? 1) + 1),
    };
  });
}

/** Nodo de regla disparada por una regla custom del usuario (id "C3" o "R_C3"). */
function esReglaCustom(n: NodoGrafo): boolean {
  if (n.tipo === "regla_custom") return true;
  return n.tipo === "regla" && /^R?_?C\d+$/i.test(n.id);
}

function bordeNodo(n: NodoGrafo): string {
  if (n.tipo === "regla" && n.alerta) return COLOR_ALERTA;
  if (esReglaCustom(n)) return COLOR_CUSTOM;
  return COLOR_TIPO[n.tipo] ?? "#8B93A7";
}

function descNodo(n: NodoGrafo): string {
  const partes = n.etiqueta.split(":");
  return partes.length > 1 ? partes.slice(1).join(":").trim() : n.etiqueta;
}

function truncar(s: string, max: number): string {
  return s.length > max ? s.slice(0, max - 1).trimEnd() + "…" : s;
}

function Lienzo({ grafo, ancho }: { grafo: Grafo; ancho: number }) {
  const layH = useMemo(() => layoutGrafo(grafo), [grafo]);
  // En contenedor angosto el flujo izquierda→derecha queda recortado y pide
  // scroll horizontal: se rota a flujo vertical que entra exacto al ancho.
  const vertical = ancho > 0 && ancho < V_UMBRAL && layH.w > ancho;
  const { pos, w, h } = useMemo(
    () => (vertical ? layoutVertical(grafo, ancho) : layH),
    [vertical, grafo, ancho, layH]
  );
  const port = useMemo(() => puertos(grafo.aristas), [grafo]);
  const [sel, setSel] = useState<string | null>(null);

  const centroH = (id: string) => {
    const p = pos.get(id);
    return p ? { cx: p.x + p.w, cy: p.y + ALTO / 2 } : null;
  };

  return (
    <>
      <svg width={w} height={h} role="img" aria-label="Grafo de inferencia">
        <defs>
          <marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 9 5 L 0 9 z" fill={COLOR_ARISTA} />
          </marker>
        </defs>

        {grafo.aristas.map((a, i) => {
          const o = pos.get(a.origen);
          const d = pos.get(a.destino);
          if (!o || !d) return null;

          let path: string;
          let labelX: number;
          let labelY: number;
          if (vertical) {
            // arista vertical: sale por abajo del origen y entra por arriba
            // del destino, anclada en "puertos" repartidos a lo ancho.
            const x1 = o.x + o.w * port[i].saliente;
            const y1 = o.y + ALTO;
            const x2 = d.x + d.w * port[i].entrante;
            const y2 = d.y;
            const dy = y2 - y1;
            const bend = Math.min(64, Math.max(16, dy * 0.45));
            let bow = 0;
            if (Math.abs(x2 - x1) < 12 && dy > ALTO + V_GAP_FILA + 8) {
              // salta una o más filas con casi el mismo x: arquear hacia un
              // costado para no cruzar por encima de los nodos intermedios
              // (alterna lado para que aristas paralelas se distingan).
              const lado = i % 2 === 0 ? 1 : -1;
              bow = lado * Math.min(40, Math.max(20, o.w * 0.22));
            }
            path = `M ${x1} ${y1} C ${x1 + bow} ${y1 + bend}, ${x2 + bow} ${y2 - bend}, ${x2} ${y2}`;
            labelX = (x1 + x2) / 2 + bow * 0.7;
            labelY = (y1 + y2) / 2;
          } else {
            const c = centroH(a.origen);
            if (!c) return null;
            const x1 = c.cx;
            const y1 = c.cy;
            const x2 = d.x;
            const y2 = d.y + ALTO / 2;
            const mx = (x1 + x2) / 2;
            path = `M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2 - 2} ${y2}`;
            labelX = mx;
            labelY = (y1 + y2) / 2 - 6;
          }

          return (
            <g key={i}>
              <path
                d={path}
                fill="none"
                stroke={COLOR_ARISTA}
                strokeWidth={a.tipo === "conclusion" ? 2.2 : 1.6}
                strokeDasharray={a.tipo === "or" ? "6 5" : undefined}
                opacity={0.85}
                markerEnd="url(#flecha)"
              />
              {a.tipo === "conclusion" && (
                <text x={labelX} y={labelY} textAnchor="middle" fontSize={9} fill="#A9A3D8">
                  {a.ciclo}
                </text>
              )}
            </g>
          );
        })}

        {[...pos.values()].map(({ nodo, x, y, w: nw }) => {
          const borde = bordeNodo(nodo);
          const seleccionado = sel === nodo.id;
          return (
            <g
              key={nodo.id}
              onClick={() => setSel(seleccionado ? null : nodo.id)}
              style={{ cursor: "pointer" }}
            >
              <title>{nodo.etiqueta}</title>
              <rect
                x={x}
                y={y}
                width={nw}
                height={ALTO}
                rx={8}
                fill={seleccionado ? "#2A2450" : RELLENO}
                stroke={borde}
                strokeWidth={seleccionado ? 2.4 : 1.4}
              />
              <text x={x + 10} y={y + 18} fontSize={11} fontWeight={700} fill="#EDEBFF" fontFamily="JetBrains Mono, Consolas, monospace">
                {nodo.id}
                {nodo.tipo === "regla" && nodo.ciclo ? `  ·c${nodo.ciclo}` : ""}
              </text>
              <text x={x + 10} y={y + 34} fontSize={10} fill="#9B93C9">
                {truncar(descNodo(nodo), Math.max(8, Math.floor((nw - 20) / 6)))}
              </text>
            </g>
          );
        })}
      </svg>
      {sel && (
        <div className="hecho-frase" style={{ padding: "6px 4px" }}>
          Nodo: {pos.get(sel)?.nodo.etiqueta ?? sel}
        </div>
      )}
    </>
  );
}

export default function GraphView({ grafos }: { grafos: Grafos }) {
  const [cual, setCual] = useState<"inferencia" | "decisiones">("inferencia");
  const grafo = cual === "inferencia" ? grafos.inferencia : grafos.decisiones;

  const wrapRef = useRef<HTMLDivElement>(null);
  const [ancho, setAncho] = useState(0);
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setAncho(el.clientWidth));
    ro.observe(el);
    setAncho(el.clientWidth);
    return () => ro.disconnect();
  }, []);

  return (
    <div>
      <div className="grafo-tabs">
        <button className={`filtro ${cual === "inferencia" ? "activo" : ""}`} onClick={() => setCual("inferencia")}>
          Inferencia
        </button>
        <button className={`filtro ${cual === "decisiones" ? "activo" : ""}`} onClick={() => setCual("decisiones")}>
          Decisiones
        </button>
      </div>
      <div className="grafo-wrap" ref={wrapRef}>
        {grafo.nodos.length === 0 ? (
          <div className="vacio-estado">Grafo vacío para esta consulta.</div>
        ) : (
          <Lienzo key={cual} grafo={grafo} ancho={ancho} />
        )}
      </div>
      <div className="grafo-leyenda">
        <span><i className="gl-dot" style={{ borderColor: "#2DD4BF" }} /> Hecho inicial</span>
        <span><i className="gl-dot" style={{ borderColor: "#A78BFA" }} /> Regla</span>
        <span><i className="gl-dot" style={{ borderColor: COLOR_CUSTOM }} /> Regla custom</span>
        <span><i className="gl-dot" style={{ borderColor: "#F43F5E" }} /> Regla de alerta</span>
        <span><i className="gl-dot" style={{ borderColor: "#60A5FA" }} /> Deducida</span>
        <span><i className="gl-dot" style={{ borderColor: "#FBBF24" }} /> Acción</span>
        <span><i className="gl-dot" style={{ borderColor: COLOR_ARISTA, borderStyle: "dashed" }} /> Premisa OR (punteada)</span>
      </div>
    </div>
  );
}
