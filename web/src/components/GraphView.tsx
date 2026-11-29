/**
 * Grafo de inferencia/decisiones renderizado con SVG propio, estilo
 * "node-editor" oscuro (como el streamlit-agraph del frontend anterior):
 * nodos tarjeta con borde coloreado por tipo, aristas bezier azul #5B8DEF.
 *
 * Layout: capas por camino más largo desde los hechos iniciales
 * (iniciales=capa 0, regla = max(premisas)+1, conclusión = regla+1),
 * columnas centradas verticalmente.
 */

import { useMemo, useState } from "react";
import type { Grafo, Grafos, NodoGrafo } from "../types";

const ANCHO = 168;
const ALTO = 46;
const GAP_X = 84;
const GAP_Y = 22;
const PAD = 18;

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
}

function layoutGrafo(grafo: Grafo): { pos: Map<string, Posicionado>; w: number; h: number } {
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

  // Agrupar por capa conservando el orden de llegada.
  const porCapa = new Map<number, NodoGrafo[]>();
  let maxCapa = 0;
  for (const n of grafo.nodos) {
    const c = capas.get(n.id) ?? 0;
    maxCapa = Math.max(maxCapa, c);
    if (!porCapa.has(c)) porCapa.set(c, []);
    porCapa.get(c)!.push(n);
  }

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
      });
    });
  }
  return { pos, w: anchoTotal, h: altoTotal };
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

function Lienzo({ grafo }: { grafo: Grafo }) {
  const { pos, w, h } = useMemo(() => layoutGrafo(grafo), [grafo]);
  const [sel, setSel] = useState<string | null>(null);

  const centro = (id: string) => {
    const p = pos.get(id);
    return p ? { cx: p.x + ANCHO, cy: p.y + ALTO / 2, dx: p.x, dy: p.y + ALTO / 2 } : null;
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
          const o = centro(a.origen);
          const d = pos.get(a.destino);
          if (!o || !d) return null;
          const x1 = o.cx;
          const y1 = o.cy;
          const x2 = d.x;
          const y2 = d.y + ALTO / 2;
          const mx = (x1 + x2) / 2;
          return (
            <g key={i}>
              <path
                d={`M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2 - 2} ${y2}`}
                fill="none"
                stroke={COLOR_ARISTA}
                strokeWidth={a.tipo === "conclusion" ? 2.2 : 1.6}
                strokeDasharray={a.tipo === "or" ? "6 5" : undefined}
                opacity={0.85}
                markerEnd="url(#flecha)"
              />
              {a.tipo === "conclusion" && (
                <text x={mx} y={(y1 + y2) / 2 - 6} textAnchor="middle" fontSize={9} fill="#A9A3D8">
                  {a.ciclo}
                </text>
              )}
            </g>
          );
        })}

        {[...pos.values()].map(({ nodo, x, y }) => {
          const borde = bordeNodo(nodo);
          const seleccionado = sel === nodo.id;
          return (
            <g
              key={nodo.id}
              onClick={() => setSel(seleccionado ? null : nodo.id)}
              style={{ cursor: "pointer" }}
            >
              <rect
                x={x}
                y={y}
                width={ANCHO}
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
                {truncar(descNodo(nodo), 26)}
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
      <div className="grafo-wrap">
        {grafo.nodos.length === 0 ? (
          <div className="vacio-estado">Grafo vacío para esta consulta.</div>
        ) : (
          <Lienzo grafo={grafo} />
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
