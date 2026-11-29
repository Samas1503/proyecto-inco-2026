/**
 * Constructor interactivo de reglas custom (vista Knowledge).
 *
 * El usuario arma la regla eligiendo proposiciones del diccionario
 * (antecedentes conectados por Y / consecuentes tras el ENTONCES) y el
 * componente llama a POST /reglas/validar con debounce ~500ms para mostrar
 * en vivo el veredicto del motor: contradicciones, solapamientos e impacto
 * simulado sobre los escenarios. Guardar dispara POST /reglas.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Check,
  CircleAlert,
  CircleMinus,
  Layers,
  Minus,
  Plus,
  Scale,
  Search,
  SendHorizonal,
  TrendingDown,
  TrendingUp,
  X,
} from "lucide-react";
import { api } from "../api";
import type {
  Proposiciones,
  ReglaCreada,
  ReglaNueva,
  ValidacionRegla,
} from "../types";
import { categoriaColor } from "../domain";

const DEBOUNCE_MS = 500;

const TIPO_CONTRADICCION: Record<string, string> = {
  insatisfacible: "Insatisfacible",
  oposicion_directa: "Oposición directa",
  conflicto_acciones: "Conflicto de acciones",
  ciclo: "Ciclo de inferencia",
};

const TIPO_SOLAPAMIENTO: Record<string, string> = {
  identica: "Idéntica",
  subsumida: "Subsumida",
  subsume: "Subsume a otra regla",
  mismo_consecuente: "Mismo consecuente",
};

const VEREDICTO: Record<
  string,
  { etiqueta: string; Icono: typeof TrendingUp; clase: string }
> = {
  mejora: { etiqueta: "Mejora el motor", Icono: TrendingUp, clase: "v-mejor" },
  empeora: { etiqueta: "Empeora / contradice", Icono: TrendingDown, clase: "v-peor" },
  mixto: { etiqueta: "Impacto mixto", Icono: Scale, clase: "v-mixto" },
  neutro: { etiqueta: "Impacto neutro", Icono: Minus, clase: "v-neutro" },
  invalida: { etiqueta: "Regla inválida", Icono: CircleAlert, clase: "v-peor" },
};

interface Props {
  proposiciones: Proposiciones;
  onGuardada: (creada: ReglaCreada) => void; // refresca lista + toast en el padre
  onVerRegla: (numero: number) => void; // scroll+highlight a una regla base
  onCerrar: () => void;
}

function descDe(props: Proposiciones, codigo: string): string {
  return props[codigo]?.desc ?? codigo;
}

// ---------------------------------------------------------------------------
// Selector multi de proposiciones: buscador + chips removibles + lista.
// ---------------------------------------------------------------------------

function SelectorProposiciones({
  props_,
  seleccion,
  onCambio,
  lado,
}: {
  props_: Proposiciones;
  seleccion: string[];
  onCambio: (sel: string[]) => void;
  lado: "si" | "entonces";
}) {
  const [buscar, setBuscar] = useState("");

  const filtradas = useMemo(() => {
    const q = buscar.trim().toLowerCase();
    return Object.entries(props_)
      .filter(
        ([codigo, p]) =>
          !q ||
          codigo.toLowerCase().includes(q) ||
          p.desc.toLowerCase().includes(q) ||
          p.categoria.toLowerCase().includes(q)
      )
      .sort(([a], [b]) => a.localeCompare(b, "es", { numeric: false }));
  }, [props_, buscar]);

  const toggle = (codigo: string) =>
    onCambio(
      seleccion.includes(codigo)
        ? seleccion.filter((c) => c !== codigo)
        : [...seleccion, codigo]
    );

  return (
    <div className={`selector-prop ${lado === "si" ? "sel-si" : "sel-ent"}`}>
      <div className="selector-head">
        <span className={`conector ${lado === "si" ? "con-si" : "con-ent"}`}>
          {lado === "si" ? "SI" : "ENTONCES"}
        </span>
        <span className="selector-hint">
          {lado === "si" ? "antecedentes · unidos por Y (AND)" : "consecuentes"}
        </span>
        <span className="selector-count">{seleccion.length || "0"}</span>
      </div>

      {seleccion.length > 0 && (
        <div className="chips-sel">
          {seleccion.map((c, i) => (
            <span key={c} className="sel-grupo">
              {i > 0 && <span className="conector-y">Y</span>}
              <button
                type="button"
                className="chip chip-sel"
                title={descDe(props_, c)}
                onClick={() => toggle(c)}
              >
                <b>{c}</b>
                <span className="chip-sel-desc">{descDe(props_, c)}</span>
                <X size={11} />
              </button>
            </span>
          ))}
        </div>
      )}

      <div className="selector-buscar">
        <Search size={13} />
        <input
          value={buscar}
          onChange={(e) => setBuscar(e.target.value)}
          placeholder="Buscar por código, descripción o categoría…"
          aria-label="Buscar proposición"
        />
      </div>

      <div className="selector-lista">
        {filtradas.length === 0 && (
          <div className="selector-vacio">Sin coincidencias para “{buscar}”.</div>
        )}
        {filtradas.map(([codigo, p]) => {
          const on = seleccion.includes(codigo);
          return (
            <button
              type="button"
              key={codigo}
              className={`sel-item ${on ? "on" : ""}`}
              onClick={() => toggle(codigo)}
            >
              <span className="sel-check">{on && <Check size={11} />}</span>
              <span className="prop-codigo" style={{ minWidth: 30 }}>{codigo}</span>
              <span className="sel-desc">{p.desc}</span>
              <span className="sel-cat" style={{ color: categoriaColor(p.categoria) }}>
                {p.categoria}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Análisis en vivo: veredicto, contradicciones, solapamientos e impacto.
// ---------------------------------------------------------------------------

function Delta({ n, invertir }: { n: number; invertir?: boolean }) {
  if (n === 0) return <span className="delta d-cero">±0</span>;
  const bueno = invertir ? n < 0 : n > 0;
  return (
    <span className={`delta ${bueno ? "d-bien" : "d-mal"}`}>
      {n > 0 ? "+" : ""}
      {n}
    </span>
  );
}

function Analisis({
  validacion,
  validando,
  error,
  onVerRegla,
}: {
  validacion: ValidacionRegla | null;
  validando: boolean;
  error: string | null;
  onVerRegla: (n: number) => void;
}) {
  return (
    <div className="analisis">
      <div className="card-titulo">
        <Layers size={13} /> Análisis en vivo
        {validando && <span className="spinner analisis-spin" />}
      </div>

      {error && <div className="aviso err">{error}</div>}

      {!validacion && !validando && !error && (
        <div className="analisis-vacio">
          Elegí al menos un antecedente y un consecuente: el motor evalúa en vivo si
          la regla contradice, se solapa o mejora la base actual.
        </div>
      )}

      {validando && !validacion && (
        <div className="analisis-vacio">Evaluando impacto sobre los escenarios…</div>
      )}

      {validacion && (
        <div className={validando ? "analisis-dim" : undefined}>
          {/* Veredicto prominente */}
          {(() => {
            const v = VEREDICTO[validacion.impacto.veredicto] ?? VEREDICTO.neutro;
            return (
              <div className={`veredicto ${v.clase}`}>
                <v.Icono size={18} />
                <div>
                  <div className="veredicto-etiqueta">{v.etiqueta}</div>
                  <div className="veredicto-resumen">{validacion.impacto.resumen}</div>
                </div>
              </div>
            );
          })()}

          {/* Errores duros — bloquean el guardado */}
          {validacion.errores.map((e, i) => (
            <div key={i} className="aviso err an-item">
              <CircleAlert size={14} /> {e}
            </div>
          ))}

          {/* Warning "nunca dispara" */}
          {validacion.impacto.nunca_dispara && !validacion.errores.length && (
            <div className="aviso warn an-item">
              <AlertTriangle size={14} /> La regla nunca llegaría a disparar en los
              escenarios simulados.
            </div>
          )}

          {/* Contradicciones (blandas — el usuario decide) */}
          {validacion.contradicciones.map((c, i) => (
            <div key={i} className="an-item an-contra">
              <div className="an-item-head">
                <AlertTriangle size={13} />
                <b>{TIPO_CONTRADICCION[c.tipo] ?? c.tipo}</b>
                {c.regla !== null && (
                  <button
                    type="button"
                    className="chip chip-rose chip-link"
                    onClick={() => onVerRegla(c.regla!)}
                    title="Ver la regla en la lista"
                  >
                    R{c.regla}
                  </button>
                )}
              </div>
              <div className="an-item-texto">{c.explicacion}</div>
            </div>
          ))}

          {/* Solapamientos */}
          {validacion.solapamientos.map((s, i) => (
            <div key={i} className="an-item an-solapa">
              <div className="an-item-head">
                <CircleMinus size={13} />
                <b>{TIPO_SOLAPAMIENTO[s.tipo] ?? s.tipo}</b>
                <button
                  type="button"
                  className="chip chip-amber chip-link"
                  onClick={() => onVerRegla(s.regla)}
                  title="Ver la regla en la lista"
                >
                  R{s.regla}
                </button>
              </div>
              <div className="an-item-texto">{s.explicacion}</div>
            </div>
          ))}

          {/* Mini-stats de impacto */}
          <div className="impacto-grid">
            <div className="imp">
              <div className="imp-num">{validacion.impacto.escenarios_simulados}</div>
              <div className="imp-sub">escenarios simulados</div>
            </div>
            <div className="imp">
              <div className="imp-num">
                {validacion.impacto.decisiones_antes} → {validacion.impacto.decisiones_despues}{" "}
                <Delta
                  n={validacion.impacto.decisiones_despues - validacion.impacto.decisiones_antes}
                />
              </div>
              <div className="imp-sub">decisiones</div>
            </div>
            <div className="imp">
              <div className="imp-num">
                {validacion.impacto.conflictos_antes} → {validacion.impacto.conflictos_despues}{" "}
                <Delta
                  n={validacion.impacto.conflictos_despues - validacion.impacto.conflictos_antes}
                  invertir
                />
              </div>
              <div className="imp-sub">conflictos de agenda</div>
            </div>
            <div className="imp">
              <div className="imp-num">
                {validacion.impacto.escenarios_nuevos_con_decision > 0 ? "+" : ""}
                {validacion.impacto.escenarios_nuevos_con_decision}
              </div>
              <div className="imp-sub">escenarios nuevos con decisión</div>
            </div>
          </div>

          {validacion.impacto.habilita_reglas.length > 0 && (
            <div className="an-habilita">
              Habilita a{" "}
              {validacion.impacto.habilita_reglas.map((n) => (
                <button
                  type="button"
                  key={n}
                  className="chip chip-teal chip-link"
                  onClick={() => onVerRegla(n)}
                  title="Ver la regla en la lista"
                >
                  R{n}
                </button>
              ))}
            </div>
          )}

          {validacion.impacto.razones.length > 0 && (
            <ul className="an-razones">
              {validacion.impacto.razones.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Constructor
// ---------------------------------------------------------------------------

export default function ReglaBuilder({ proposiciones, onGuardada, onVerRegla, onCerrar }: Props) {
  const [antecedentes, setAntecedentes] = useState<string[]>([]);
  const [consecuentes, setConsecuentes] = useState<string[]>([]);
  const [descripcion, setDescripcion] = useState("");
  const [salienceTxt, setSalienceTxt] = useState("0");
  const [avanzado, setAvanzado] = useState(false);

  const [validacion, setValidacion] = useState<ValidacionRegla | null>(null);
  const [validando, setValidando] = useState(false);
  const [errVal, setErrVal] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const seq = useRef(0);

  const completa = antecedentes.length > 0 && consecuentes.length > 0;
  const salience = Number.parseInt(salienceTxt, 10) || 0;

  // Análisis en vivo con debounce: solo cuando la regla tiene ambos lados.
  useEffect(() => {
    if (!completa) {
      setValidacion(null);
      setErrVal(null);
      setValidando(false);
      return;
    }
    setValidando(true);
    const id = ++seq.current;
    const t = window.setTimeout(() => {
      const body: ReglaNueva = {
        antecedentes,
        consecuentes,
        descripcion: descripcion.trim(),
        salience,
      };
      api
        .validarRegla(body)
        .then((v) => {
          if (seq.current !== id) return;
          setValidacion(v);
          setErrVal(null);
          setValidando(false);
        })
        .catch((e: Error) => {
          if (seq.current !== id) return;
          setErrVal(e.message);
          setValidando(false);
        });
    }, DEBOUNCE_MS);
    return () => window.clearTimeout(t);
  }, [antecedentes, consecuentes, descripcion, salience, completa]);

  const bloqueado =
    !completa ||
    !descripcion.trim() ||
    guardando ||
    (validacion !== null && !validacion.valida);

  const advertenciaBlanda =
    validacion !== null &&
    validacion.valida &&
    validacion.contradicciones.length > 0;

  const guardar = async () => {
    setGuardando(true);
    try {
      const creada = await api.crearRegla({
        antecedentes,
        consecuentes,
        descripcion: descripcion.trim(),
        salience,
      });
      setAntecedentes([]);
      setConsecuentes([]);
      setDescripcion("");
      setSalienceTxt("0");
      setValidacion(null);
      onGuardada(creada);
    } catch (e) {
      setErrVal((e as Error).message);
    } finally {
      setGuardando(false);
    }
  };

  // Sentencia legible: SI <desc A> Y <desc B> ENTONCES <desc T>
  const sentencia = (lado: string[], vacio: string) =>
    lado.length
      ? lado.map((c) => descDe(proposiciones, c)).join(" Y ")
      : vacio;

  return (
    <div className="card constructor">
      <div className="fila" style={{ marginBottom: 14 }}>
        <div className="card-titulo" style={{ margin: 0 }}>
          <Plus size={14} /> Nueva regla
          <span className="chip chip-violet">custom</span>
        </div>
        <button type="button" className="icon-btn" onClick={onCerrar} title="Cerrar constructor" aria-label="Cerrar">
          <X size={15} />
        </button>
      </div>

      <div className="constructor-grid">
        {/* Columna izquierda: armado de la regla */}
        <div className="constructor-col">
          <SelectorProposiciones
            props_={proposiciones}
            seleccion={antecedentes}
            onCambio={setAntecedentes}
            lado="si"
          />
          <SelectorProposiciones
            props_={proposiciones}
            seleccion={consecuentes}
            onCambio={setConsecuentes}
            lado="entonces"
          />

          {/* Vista previa como sentencia legible */}
          <div className="sentencia">
            <span className="prem">SI {sentencia(antecedentes, "…")}</span>
            <span className="flecha">↓ ENTONCES</span>
            <span className="conc">{sentencia(consecuentes, "…")}</span>
            {(antecedentes.length > 0 || consecuentes.length > 0) && (
              <span className="formal">
                {antecedentes.join(" ∧ ") || "?"}
                {" → "}
                {consecuentes.join(" ∧ ") || "?"}
              </span>
            )}
          </div>

          <div className="campo">
            <label>Nombre de la regla (descripción)</label>
            <input
              value={descripcion}
              onChange={(e) => setDescripcion(e.target.value)}
              placeholder="p. ej. “Domingo de crisis: dar de baja y sugerir delivery”"
              maxLength={160}
            />
          </div>

          <button
            type="button"
            className="avanzado-toggle"
            onClick={() => setAvanzado((v) => !v)}
          >
            {avanzado ? "▾" : "▸"} Opciones avanzadas
          </button>
          {avanzado && (
            <div className="campo campo-salience">
              <label>Salience (prioridad de agenda, default 0)</label>
              <input
                value={salienceTxt}
                onChange={(e) => setSalienceTxt(e.target.value.replace(/[^0-9-]/g, ""))}
                inputMode="numeric"
                placeholder="0"
              />
              <div className="input-ayuda" style={{ marginTop: 4 }}>
                En empates de agenda, el motor dispara primero la regla de mayor salience.
              </div>
            </div>
          )}

          {advertenciaBlanda && (
            <div className="aviso warn" style={{ marginTop: 10 }}>
              <AlertTriangle size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} />
              La regla tiene contradicciones con la base actual. Podés guardarla igual —
              es tu base de conocimiento y el motor resolverá por salience.
            </div>
          )}

          <div className="constructor-foot">
            <button className="boton-primario" onClick={guardar} disabled={bloqueado}>
              <SendHorizonal size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} />
              {guardando ? "Guardando…" : "Guardar regla"}
            </button>
            {!descripcion.trim() && completa && (
              <span className="stat-sub">Ponele un nombre para guardarla.</span>
            )}
            {validacion && !validacion.valida && (
              <span className="stat-sub" style={{ color: "var(--pink)" }}>
                Corregí los errores para poder guardar.
              </span>
            )}
          </div>
        </div>

        {/* Columna derecha: análisis en vivo */}
        <div className="constructor-col">
          <Analisis
            validacion={validacion}
            validando={validando}
            error={errVal}
            onVerRegla={onVerRegla}
          />
        </div>
      </div>
    </div>
  );
}
