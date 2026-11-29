/**
 * Knowledge: base de conocimiento del SBC.
 * Sub-vistas: las reglas (30 base filtrables por módulo A–E + las reglas
 * custom del usuario con badge violeta) y el diccionario de 66 proposiciones
 * A..BN (filtrable por categoría).
 *
 * El botón "Nueva regla" abre el constructor interactivo (ReglaBuilder):
 * elige antecedentes/consecuentes del diccionario y muestra en vivo el
 * análisis de POST /reglas/validar (contradicciones, solapamientos, impacto).
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, BookOpen, Plus, Shapes, Trash2 } from "lucide-react";
import { api } from "../api";
import type { Estadisticas, Proposiciones, ReglaCustom, ReglaInfo } from "../types";
import {
  categoriaColor,
  etiquetaRegla,
  fmtCerteza,
  fmtFecha,
  moduloDeRegla,
  MODULOS,
  MODULO_ORDEN,
  type Modulo,
} from "../domain";
import ReglaBuilder from "./ReglaBuilder";

type SubVista = "reglas" | "proposiciones";
type FiltroReglas = Modulo | "todas" | "custom";

const COLOR_CUSTOM = "#8B5CF6";

interface Props {
  onToast: (texto: string, error?: boolean) => void;
}

export default function KnowledgeView({ onToast }: Props) {
  const [sub, setSub] = useState<SubVista>("reglas");
  const [reglas, setReglas] = useState<ReglaInfo[] | null>(null);
  const [custom, setCustom] = useState<ReglaCustom[] | null>(null);
  const [props_, setProps] = useState<Proposiciones | null>(null);
  const [stats, setStats] = useState<Estadisticas | null>(null);
  const [filtroMod, setFiltroMod] = useState<FiltroReglas>("todas");
  const [filtroCat, setFiltroCat] = useState<string>("todas");
  const [error, setError] = useState<string | null>(null);
  const [constructorAbierto, setConstructorAbierto] = useState(false);
  const [confirmando, setConfirmando] = useState<number | null>(null); // id custom a eliminar
  const [eliminando, setEliminando] = useState(false);
  const [resaltar, setResaltar] = useState<number | null>(null); // regla base a flashear

  const cargarCustom = useCallback(() => {
    api
      .reglasCustom()
      .then((r) => setCustom(r.reglas))
      .catch(() => setCustom([]));
  }, []);

  useEffect(() => {
    api.reglas().then(setReglas).catch((e: Error) => setError(e.message));
    api.proposiciones().then(setProps).catch(() => {});
    api.estadisticas().then(setStats).catch(() => {});
    cargarCustom();
  }, [cargarCustom]);

  const reglasFiltradas = useMemo(
    () =>
      (reglas ?? []).filter(
        (r) =>
          filtroMod !== "custom" &&
          (filtroMod === "todas" || moduloDeRegla(r.numero) === filtroMod)
      ),
    [reglas, filtroMod]
  );

  const customVisibles = useMemo(
    () => (filtroMod === "custom" || filtroMod === "todas" ? custom ?? [] : []),
    [custom, filtroMod]
  );

  const categorias = useMemo(
    () => [...new Set(Object.values(props_ ?? {}).map((p) => p.categoria))].sort(),
    [props_]
  );

  const propsFiltradas = useMemo(
    () =>
      Object.entries(props_ ?? {})
        .filter(([, p]) => filtroCat === "todas" || p.categoria === filtroCat)
        .sort(([a], [b]) => a.localeCompare(b)),
    [props_, filtroCat]
  );

  /** Chips de contradicción/solapamiento: lleva a la regla base y la flashea. */
  const verRegla = useCallback((numero: number) => {
    setSub("reglas");
    setFiltroMod("todas");
    setResaltar(numero);
    // esperar un tick para que la card esté en el DOM si cambió el filtro
    window.setTimeout(() => {
      document
        .getElementById(`regla-${numero}`)
        ?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 60);
    window.setTimeout(() => setResaltar((r) => (r === numero ? null : r)), 2400);
  }, []);

  const descDe = (codigo: string) => props_?.[codigo]?.desc ?? codigo;

  const eliminarCustom = async (id: number) => {
    setEliminando(true);
    try {
      await api.eliminarReglaCustom(id);
      setConfirmando(null);
      cargarCustom();
      onToast(`Regla R_C${id} eliminada de la base.`);
    } catch (e) {
      onToast((e as Error).message, true);
    } finally {
      setEliminando(false);
    }
  };

  const nCustom = custom?.length ?? 0;

  return (
    <div className="vista">
      <div className="fila" style={{ marginBottom: 4 }}>
        <h1 className="vista-titulo">Knowledge</h1>
        {sub === "reglas" && !constructorAbierto && (
          <button
            className="boton-sec boton-nueva"
            onClick={() => {
              setConstructorAbierto(true);
              window.setTimeout(
                () =>
                  document
                    .getElementById("constructor-regla")
                    ?.scrollIntoView({ behavior: "smooth", block: "start" }),
                60
              );
            }}
          >
            <Plus size={13} /> Nueva regla
          </button>
        )}
      </div>
      <p className="vista-sub">
        Base de conocimiento: 30 reglas de producción en cinco módulos (A–E), las reglas
        custom del usuario y el diccionario canónico de 66 proposiciones simbólicas A..BN.
      </p>

      <div className="filtros">
        <button className={`filtro ${sub === "reglas" ? "activo" : ""}`} onClick={() => setSub("reglas")}>
          <BookOpen size={12} style={{ verticalAlign: "-2px", marginRight: 5 }} />
          Reglas ({30 + nCustom})
        </button>
        <button className={`filtro ${sub === "proposiciones" ? "activo" : ""}`} onClick={() => setSub("proposiciones")}>
          <Shapes size={12} style={{ verticalAlign: "-2px", marginRight: 5 }} />
          Proposiciones (A–BN)
        </button>
      </div>

      {error && <div className="aviso err" style={{ marginBottom: 14 }}>{error}</div>}

      {sub === "reglas" && (
        <>
          {constructorAbierto && props_ && (
            <div id="constructor-regla" style={{ marginBottom: 16 }}>
              <ReglaBuilder
                proposiciones={props_}
                onCerrar={() => setConstructorAbierto(false)}
                onVerRegla={verRegla}
                onGuardada={(creada) => {
                  cargarCustom();
                  onToast(`Regla R_C${creada.id} guardada en la base de conocimiento.`);
                }}
              />
            </div>
          )}

          <div className="filtros">
            <button className={`filtro ${filtroMod === "todas" ? "activo" : ""}`} onClick={() => setFiltroMod("todas")}>
              Todas
            </button>
            {MODULO_ORDEN.map((m) => (
              <button
                key={m}
                className={`filtro ${filtroMod === m ? "activo" : ""}`}
                onClick={() => setFiltroMod(m)}
                style={filtroMod === m ? { borderColor: MODULOS[m].color } : undefined}
              >
                {m} · {MODULOS[m].nombre}
              </button>
            ))}
            <button
              className={`filtro ${filtroMod === "custom" ? "activo" : ""}`}
              onClick={() => setFiltroMod("custom")}
              style={filtroMod === "custom" ? { borderColor: COLOR_CUSTOM } : undefined}
            >
              Custom{nCustom > 0 ? ` (${nCustom})` : ""}
            </button>
          </div>

          {!reglas && !error && <div className="cargando"><div className="spinner" /> Cargando reglas…</div>}

          <div className="reglas-grid">
            {customVisibles.map((r) => (
              <div key={`C${r.id}`} className="card regla-card regla-custom" id={`regla-C${r.id}`}>
                <div className="fila">
                  <span className="decision-regla" style={{ color: "var(--violet-2)" }}>
                    R_C{r.id}
                  </span>
                  <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                    <span className="chip chip-violet">custom</span>
                    {r.salience !== 0 && (
                      <span className="chip" title="Prioridad de agenda">salience {r.salience}</span>
                    )}
                  </div>
                </div>
                <div className="regla-custom-nombre">{r.descripcion}</div>
                <div className="regla-flujo">
                  <span className="prem">SI {r.antecedentes.map(descDe).join(" Y ")}</span>
                  <span className="flecha">↓ ENTONCES</span>
                  <span className="conc">{r.consecuentes.map(descDe).join(" Y ")}</span>
                </div>
                <div className="decision-foot">
                  <span className="formal">
                    {r.antecedentes.join(" ∧ ")} → {r.consecuentes.join(" ∧ ")}
                  </span>
                  {r.consecuentes.map((c) => (
                    <span key={c} className="chip chip-codigo">{c}</span>
                  ))}
                  <span className="certeza">{fmtFecha(r.ts)}</span>
                </div>
                <div className="regla-custom-acciones">
                  {confirmando === r.id ? (
                    <span className="confirm-inline">
                      ¿Eliminar R_C{r.id}?
                      <button
                        className="chip chip-rose chip-link"
                        disabled={eliminando}
                        onClick={() => eliminarCustom(r.id)}
                      >
                        {eliminando ? "Eliminando…" : "Sí, eliminar"}
                      </button>
                      <button
                        className="chip chip-link"
                        disabled={eliminando}
                        onClick={() => setConfirmando(null)}
                      >
                        Cancelar
                      </button>
                    </span>
                  ) : (
                    <button
                      type="button"
                      className="icon-btn"
                      title={`Eliminar regla custom R_C${r.id}`}
                      aria-label={`Eliminar regla custom R_C${r.id}`}
                      onClick={() => setConfirmando(r.id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  )}
                </div>
              </div>
            ))}

            {filtroMod === "custom" && customVisibles.length === 0 && custom !== null && (
              <div className="vacio-estado card">
                No hay reglas custom todavía. Creá la primera con “Nueva regla”.
              </div>
            )}

            {reglasFiltradas.map((r) => {
              const mod = moduloDeRegla(r.numero);
              const cert = stats?.reglas?.[String(r.numero)];
              return (
                <div
                  key={r.numero}
                  id={`regla-${r.numero}`}
                  className={`card regla-card ${resaltar === r.numero ? "flash" : ""}`}
                >
                  <div className="fila">
                    <span className="decision-regla" style={{ color: MODULOS[mod].color }}>
                      {etiquetaRegla(r.numero)}
                    </span>
                    <div style={{ display: "flex", gap: 6 }}>
                      <span className={`chip ${r.tipo === "alerta" ? "chip-rose" : "chip-teal"}`}>
                        {r.tipo === "alerta" && <AlertTriangle size={10} />}
                        {r.tipo === "alerta" ? "Alerta" : "Sugerencia"}
                      </span>
                      <span className="chip" title={`Módulo ${mod}: ${MODULOS[mod].nombre}`} style={{ color: MODULOS[mod].color }}>
                        {mod}
                      </span>
                    </div>
                  </div>
                  <div className="regla-flujo">
                    <span className="prem">SI {r.premisa}</span>
                    <span className="flecha">↓ ENTONCES</span>
                    <span className="conc">{r.conclusion}</span>
                  </div>
                  <div className="decision-foot">
                    {r.formal && <span className="formal">{r.formal}</span>}
                    {r.deduce.map((c) => (
                      <span key={c} className="chip chip-codigo">{c}</span>
                    ))}
                    {cert && (cert.disparos > 0 || cert.certeza !== null) && (
                      <span className="certeza">
                        {cert.disparos} disparos · certeza <b>{fmtCerteza(cert.certeza)}</b>
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}

      {sub === "proposiciones" && (
        <>
          <div className="filtros">
            <button className={`filtro ${filtroCat === "todas" ? "activo" : ""}`} onClick={() => setFiltroCat("todas")}>
              Todas
            </button>
            {categorias.map((c) => (
              <button
                key={c}
                className={`filtro ${filtroCat === c ? "activo" : ""}`}
                onClick={() => setFiltroCat(c)}
                style={filtroCat === c ? { borderColor: categoriaColor(c) } : undefined}
              >
                {c}
              </button>
            ))}
          </div>
          {!props_ && !error && <div className="cargando"><div className="spinner" /> Cargando diccionario…</div>}
          <div className="props-grid">
            {propsFiltradas.map(([codigo, p]) => (
              <div key={codigo} className="card prop-card">
                <span className="prop-codigo">{codigo}</span>
                <div>
                  <div className="prop-desc">{p.desc}</div>
                  <div className="prop-cat" style={{ color: categoriaColor(p.categoria) }}>
                    {p.categoria}{p.ranura ? ` · ${p.ranura}` : ""}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
