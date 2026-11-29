/**
 * Knowledge: base de conocimiento del SBC.
 * Sub-vistas: las 30 reglas (filtrables por módulo A–E) y el diccionario
 * de 66 proposiciones A..BN (filtrable por categoría).
 */

import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, BookOpen, Shapes } from "lucide-react";
import { api } from "../api";
import type { Estadisticas, Proposiciones, ReglaInfo } from "../types";
import {
  categoriaColor,
  etiquetaRegla,
  fmtCerteza,
  moduloDeRegla,
  MODULOS,
  MODULO_ORDEN,
  type Modulo,
} from "../domain";

type SubVista = "reglas" | "proposiciones";

export default function KnowledgeView() {
  const [sub, setSub] = useState<SubVista>("reglas");
  const [reglas, setReglas] = useState<ReglaInfo[] | null>(null);
  const [props_, setProps] = useState<Proposiciones | null>(null);
  const [stats, setStats] = useState<Estadisticas | null>(null);
  const [filtroMod, setFiltroMod] = useState<Modulo | "todas">("todas");
  const [filtroCat, setFiltroCat] = useState<string>("todas");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.reglas().then(setReglas).catch((e: Error) => setError(e.message));
    api.proposiciones().then(setProps).catch(() => {});
    api.estadisticas().then(setStats).catch(() => {});
  }, []);

  const reglasFiltradas = useMemo(
    () => (reglas ?? []).filter((r) => filtroMod === "todas" || moduloDeRegla(r.numero) === filtroMod),
    [reglas, filtroMod]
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

  return (
    <div className="vista">
      <h1 className="vista-titulo">Knowledge</h1>
      <p className="vista-sub">
        Base de conocimiento: 30 reglas de producción en cinco módulos (A–E) y el diccionario
        canónico de 66 proposiciones simbólicas A..BN.
      </p>

      <div className="filtros">
        <button className={`filtro ${sub === "reglas" ? "activo" : ""}`} onClick={() => setSub("reglas")}>
          <BookOpen size={12} style={{ verticalAlign: "-2px", marginRight: 5 }} />
          Reglas (30)
        </button>
        <button className={`filtro ${sub === "proposiciones" ? "activo" : ""}`} onClick={() => setSub("proposiciones")}>
          <Shapes size={12} style={{ verticalAlign: "-2px", marginRight: 5 }} />
          Proposiciones (A–BN)
        </button>
      </div>

      {error && <div className="aviso err" style={{ marginBottom: 14 }}>{error}</div>}

      {sub === "reglas" && (
        <>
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
          </div>

          {!reglas && !error && <div className="cargando"><div className="spinner" /> Cargando reglas…</div>}

          <div className="reglas-grid">
            {reglasFiltradas.map((r) => {
              const mod = moduloDeRegla(r.numero);
              const cert = stats?.reglas?.[String(r.numero)];
              return (
                <div key={r.numero} className="card regla-card">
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
