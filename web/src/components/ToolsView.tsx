/**
 * Tools: cómo hablar con el motor fuera de esta UI — CLI `sbc`, REPL,
 * API REST y estado del backend. Copia fiel de docs/08_manual_del_agente.
 */

import { BookText, Server, Terminal } from "lucide-react";
import type { Salud } from "../types";
import { API_BASE, MODO_MOCK } from "../api";

interface Props {
  salud: Salud | null;
}

const ENDPOINTS: { metodo: "GET" | "POST"; ruta: string; desc: string }[] = [
  { metodo: "GET", ruta: "/salud", desc: "Estado del servicio (motor, reglas, versión)" },
  { metodo: "POST", ruta: "/consultar", desc: "Inferencia: {texto} en lenguaje natural o {hechos} por código" },
  { metodo: "POST", ruta: "/caso/{n}", desc: "Ejecuta un caso formal (1, 2 o 3)" },
  { metodo: "GET", ruta: "/historial?limite=N", desc: "Consultas recientes persistidas" },
  { metodo: "GET", ruta: "/estadisticas", desc: "Disparos y certeza empírica por regla" },
  { metodo: "POST", ruta: "/feedback", desc: "Resultado real de una recomendación" },
  { metodo: "GET", ruta: "/reglas", desc: "Catálogo R1..R30 con justificación" },
  { metodo: "GET", ruta: "/proposiciones", desc: "Diccionario canónico A..BN" },
  { metodo: "GET", ruta: "/casos", desc: "Metadata de los casos formales" },
];

const CODE_API = `$ pip install -e "./backend[api]"   # extra FastAPI/Uvicorn
$ uvicorn motor_sbc.api:app --port 8000   # Swagger en /docs
$ curl localhost:8000/salud`;

const CODE_CLI = `$ sbc                                    # REPL interactivo sbc>
$ sbc --texto "hace frío y vienen familias"
$ sbc --caso 1                           # caso formal
$ sbc --hechos frio,familia              # códigos o aliases
$ sbc --caso 3 --json                    # salida scriptable
$ sbc --caso 1 --grafo c1.dot            # exporta grafos DOT`;

const CODE_PY = `from motor_sbc import AgenteSBC

agente = AgenteSBC()
agente.cargar_caso(1)               # o cargar_texto(...)
r = agente.consultar()              # dict JSON-able

r["deducidas"]            # proposiciones nuevas
r["traza"]                # justificación por paso
r["preguntas_sugeridas"]  # cadenas casi completas
r["grafos"]["inferencia"] # nodos + aristas`;

export default function ToolsView({ salud }: Props) {
  const online = salud?.estado === "ok";
  return (
    <div className="vista">
      <h1 className="vista-titulo">Tools</h1>
      <p className="vista-sub">
        El agente es una fachada única (<code>AgenteSBC</code>): esta web, la CLI, el REPL y la
        API REST son canales equivalentes sobre el mismo motor.
      </p>

      <div className="tools-grid">
        <div className="card">
          <div className="card-titulo"><Server size={13} /> Backend</div>
          <div className="fila" style={{ marginBottom: 10 }}>
            <div className={`agente-estado ${online ? "on" : "off"}`} style={{ fontWeight: 600 }}>
              <span className={`punto ${online ? "on" : "off"}`} />
              {online ? "API en línea" : "API sin conexión"}
            </div>
            <span className="chip chip-codigo">{MODO_MOCK ? "mocks" : API_BASE}</span>
          </div>
          <div className="stat-sub" style={{ marginBottom: 10 }}>
            {online
              ? `${salud?.motor} · ${salud?.reglas} reglas · v${salud?.version}`
              : "Levantar el backend y esta pantalla se conecta sola."}
          </div>
          <div className="code">{CODE_API}</div>
        </div>

        <div className="card">
          <div className="card-titulo"><Terminal size={13} /> CLI y REPL</div>
          <div className="code">{CODE_CLI}</div>
        </div>

        <div className="card">
          <div className="card-titulo"><BookText size={13} /> Endpoints REST</div>
          {ENDPOINTS.map((e) => (
            <div key={e.ruta} className="endpoint">
              <span className={`metodo ${e.metodo.toLowerCase()}`}>{e.metodo}</span>
              <span className="ruta">{e.ruta}</span>
              <span className="desc">{e.desc}</span>
            </div>
          ))}
        </div>

        <div className="card">
          <div className="card-titulo"><BookText size={13} /> Desde Python</div>
          <div className="code">{CODE_PY}</div>
        </div>
      </div>
    </div>
  );
}
