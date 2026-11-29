/**
 * Burbuja rica del agente: interpretación (parseo), decisiones (traza),
 * preguntas sugeridas clickeables y toggle del grafo de inferencia.
 */

import { useState } from "react";
import {
  AlertTriangle,
  Check,
  CircleHelp,
  GitFork,
  Lightbulb,
  ScanSearch,
  X,
} from "lucide-react";
import type {
  MensajeAgente,
  PasoTraza,
  PreguntaSugerida,
  Proposiciones,
} from "../types";
import { fmtCerteza, fmtHora } from "../domain";
import GraphView from "./GraphView";

interface Props {
  msg: MensajeAgente;
  props_: Proposiciones;
  onConfirmar: (pregunta: PreguntaSugerida, iniciales: string[]) => void;
  ocupado: boolean;
}

function desc(props: Proposiciones, codigo: string): string {
  return props[codigo]?.desc ?? codigo;
}

function Decision({ paso, certezas }: { paso: PasoTraza; certezas: Record<string, { certeza: number | null }> | undefined }) {
  const alerta = paso.tipo === "alerta";
  const custom = paso.custom === true || typeof paso.regla === "string"; // "C<id>"
  const cert = certezas?.[String(paso.regla)]?.certeza;
  return (
    <div className={`decision ${alerta ? "alerta" : ""} ${custom ? "custom" : ""}`}>
      <div className="decision-head">
        {alerta ? <AlertTriangle size={14} color="#fb7185" /> : <Lightbulb size={14} color={custom ? "#a78bfa" : "#2dd4bf"} />}
        <span className="decision-regla">{paso.etiqueta || `R_${paso.regla}`}</span>
        <span className={`chip ${alerta ? "chip-rose" : "chip-teal"}`}>{alerta ? "Alerta" : "Sugerencia"}</span>
        {custom && <span className="chip chip-violet">custom</span>}
        {paso.formal && <span className="formal">{paso.formal}</span>}
      </div>
      <div className="decision-conclusion">{paso.conclusion}</div>
      {paso.premisa && (
        <div className="decision-premisa">
          porque <b>{paso.premisa}</b>
        </div>
      )}
      {(paso.deduce.length > 0 || cert !== null) && (
        <div className="decision-foot">
          {paso.deduce.map((c) => (
            <span key={c} className="chip chip-codigo">{c}</span>
          ))}
          {cert !== null && cert !== undefined && (
            <span className="certeza">certeza empírica <b>{fmtCerteza(cert)}</b></span>
          )}
        </div>
      )}
    </div>
  );
}

export default function AgentBubble({ msg, props_, onConfirmar, ocupado }: Props) {
  // ?g=1 en la URL deja el grafo abierto (deep-link/debug).
  const [verGrafo, setVerGrafo] = useState(
    () => new URLSearchParams(window.location.search).has("g")
  );

  if (msg.cargando) {
    return (
      <div className="burbuja">
        <div className="typing"><span /><span /><span /></div>
      </div>
    );
  }

  if (msg.error) {
    return (
      <div className="burbuja" style={{ borderColor: "rgba(244,63,94,0.45)" }}>
        <div className="aviso err">{msg.error}</div>
        <div className="msg-hora">{fmtHora(msg.ts)}</div>
      </div>
    );
  }

  const r = msg.resultado;
  if (!r) return null;
  const parseo = r.parseo;
  const traza = r.traza ?? [];
  const preguntas = r.preguntas_sugeridas ?? [];
  const nAlertas = traza.filter((p) => p.tipo === "alerta").length;

  return (
    <div className="burbuja">
      {/* Interpretación del texto en lenguaje natural */}
      {parseo && (
        <div className="seccion">
          <div className="seccion-titulo"><ScanSearch size={13} /> Interpretación</div>
          {parseo.reconocidos.length === 0 && parseo.negados.length === 0 && (
            <div className="aviso info">
              No reconocí hechos del dominio en el texto. Probá mencionar clima (frío, sol),
              clientes (familias, jóvenes, grupos), stock (faltantes, mercadería) o eventos.
            </div>
          )}
          {parseo.reconocidos.map((h, i) => (
            <div key={i} className="hecho">
              <Check size={14} className="tick" />
              <div>
                <b className="prop-codigo" style={{ padding: "1px 6px", fontSize: 11 }}>{h.codigo}</b>{" "}
                {desc(props_, h.codigo)}{" "}
                {h.implicado && <span className="hecho-implicado">· implicado</span>}
                <div className="hecho-frase">reconocido en: “{h.frase}”</div>
              </div>
            </div>
          ))}
          {parseo.negados.map((h, i) => (
            <div key={i} className="hecho negado">
              <X size={14} className="tick" />
              <div>
                <b className="prop-codigo" style={{ padding: "1px 6px", fontSize: 11 }}>{h.codigo}</b>{" "}
                {desc(props_, h.codigo)}
                <div className="hecho-frase">descartado por negación en: “{h.frase}”</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {r.no_reconocidos && r.no_reconocidos.length > 0 && (
        <div className="seccion">
          <div className="aviso info">
            No reconocí: {r.no_reconocidos.map((n) => `“${n}”`).join(", ")}
          </div>
        </div>
      )}

      {/* Decisiones / traza del encadenamiento */}
      <div className="seccion">
        <div className="seccion-titulo">
          <Lightbulb size={13} />
          {traza.length > 0
            ? `Decisiones · ${traza.length} regla${traza.length === 1 ? "" : "s"} disparada${traza.length === 1 ? "" : "s"}${nAlertas ? ` · ${nAlertas} alerta${nAlertas === 1 ? "" : "s"}` : ""}`
            : "Decisiones"}
        </div>
        {traza.length === 0 ? (
          <div className="aviso info">
            El motor no disparó reglas con esos hechos. Completá la información que falta abajo
            o reformulá la consulta.
          </div>
        ) : (
          traza.map((p, i) => <Decision key={i} paso={p} certezas={r.certezas} />)
        )}
      </div>

      {/* Preguntas del motor (cadenas casi completas) */}
      {preguntas.length > 0 && (
        <div className="seccion">
          <div className="seccion-titulo"><CircleHelp size={13} /> El motor pregunta</div>
          <div className="preguntas">
            {preguntas.map((p, i) => (
              <button
                key={i}
                className="pregunta-chip"
                disabled={ocupado}
                title={`Confirmar hecho ${p.faltante} — completa la regla R${p.regla}`}
                onClick={() => onConfirmar(p, r.iniciales)}
              >
                {p.pregunta}
              </button>
            ))}
          </div>
          <div className="pregunta-ayuda">
            Clic para confirmar el hecho y re-consultar con él agregado.
          </div>
        </div>
      )}

      {/* Deducidas + grafo */}
      <div className="seccion" style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        {r.iniciales.map((c) => (
          <span key={c} className="chip" title={desc(props_, c)}>{c}</span>
        ))}
        {r.deducidas.length > 0 && (
          <>
            <span className="stat-sub">→</span>
            {r.deducidas.map((c) => (
              <span key={c} className="chip chip-blue" title={desc(props_, c)}>{c}</span>
            ))}
          </>
        )}
        {r.grafos && r.grafos.inferencia.nodos.length > 0 && (
          <button className="grafo-toggle" onClick={() => setVerGrafo((v) => !v)}>
            <GitFork size={13} />
            {verGrafo ? "Ocultar grafo" : "Grafo de inferencia"}
          </button>
        )}
      </div>

      {verGrafo && r.grafos && <GraphView grafos={r.grafos} />}

      <div className="msg-hora">
        {fmtHora(msg.ts)}
        {r.consulta_id ? ` · consulta #${r.consulta_id}` : ""}
      </div>
    </div>
  );
}
