/**
 * Analytics: estadísticas del ciclo de mejora de la base de conocimiento —
 * uso de reglas (donut por módulo, top reglas), certeza empírica con barras
 * y el formulario de feedback conectado a POST /feedback.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MessageSquareText, RefreshCw, SendHorizonal } from "lucide-react";
import { api } from "../api";
import type { Estadisticas, ReglaInfo } from "../types";
import { fmtCerteza, moduloDeRegla, MODULOS, MODULO_ORDEN } from "../domain";

interface Props {
  refreshKey: number;
  ultimaConsultaId?: number;
  onToast: (texto: string, error?: boolean) => void;
}

// Las claves de stats.reglas pueden incluir reglas custom ("C3"): estos
// helpers evitan romper moduloDeRegla(Number) y los labels "R<n>".
const esIdBase = (k: string) => Number.isFinite(Number(k));
const etiquetaDe = (k: string) => (esIdBase(k) ? `R${k}` : `R_${k}`);

const TT_STYLE = {
  contentStyle: {
    background: "#1A1F2B",
    border: "1px solid #262C3A",
    borderRadius: 10,
    fontSize: 12,
    color: "#E6E9F0",
  },
  labelStyle: { color: "#8B93A7" },
  itemStyle: { color: "#E6E9F0" },
} as const;

export default function AnalyticsView({ refreshKey, ultimaConsultaId, onToast }: Props) {
  const [stats, setStats] = useState<Estadisticas | null>(null);
  const [reglas, setReglas] = useState<ReglaInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [fRegla, setFRegla] = useState(5);
  const [fAplicada, setFAplicada] = useState<boolean>(true);
  const [fFunciono, setFFunciono] = useState<boolean | null>(true);
  const [fNota, setFNota] = useState("");
  const [fConsultaId, setFConsultaId] = useState<string>("");
  const [enviando, setEnviando] = useState(false);

  const cargar = useCallback(() => {
    api.estadisticas().then(setStats).catch((e: Error) => setError(e.message));
    api.reglas().then(setReglas).catch(() => {});
  }, []);

  useEffect(cargar, [cargar, refreshKey]);

  // pre-llenar consulta_id con la última consulta hecha en el chat
  useEffect(() => {
    if (ultimaConsultaId) setFConsultaId(String(ultimaConsultaId));
  }, [ultimaConsultaId]);

  const resumen = useMemo(() => {
    const rs = Object.entries(stats?.reglas ?? {});
    const disparos = rs.reduce((a, [, s]) => a + s.disparos, 0);
    const aplicadas = rs.reduce((a, [, s]) => a + s.aplicadas, 0);
    const conCerteza = rs.filter(([, s]) => s.certeza !== null);
    const media =
      conCerteza.length > 0
        ? conCerteza.reduce((a, [, s]) => a + (s.certeza ?? 0), 0) / conCerteza.length
        : null;
    return { disparos, aplicadas, media, conFeedback: conCerteza.length };
  }, [stats]);

  const porModulo = useMemo(() => {
    const acc: Record<string, number> = { A: 0, B: 0, C: 0, D: 0, E: 0 };
    for (const [n, s] of Object.entries(stats?.reglas ?? {})) {
      if (!esIdBase(n)) continue; // custom: sin módulo propio
      acc[moduloDeRegla(Number(n))] += s.disparos;
    }
    return MODULO_ORDEN.map((m) => ({ modulo: m, nombre: MODULOS[m].nombre, disparos: acc[m] }));
  }, [stats]);

  const topReglas = useMemo(
    () =>
      Object.entries(stats?.reglas ?? {})
        .map(([n, s]) => ({
          regla: etiquetaDe(n),
          disparos: s.disparos,
          color: esIdBase(n) ? MODULOS[moduloDeRegla(Number(n))].color : "#8B5CF6",
        }))
        .filter((r) => r.disparos > 0)
        .sort((a, b) => b.disparos - a.disparos)
        .slice(0, 8),
    [stats]
  );

  const certezas = useMemo(
    () =>
      Object.entries(stats?.reglas ?? {})
        .map(([n, s]) => ({ clave: n, etiqueta: etiquetaDe(n), ...s }))
        .filter((s) => s.aplicadas > 0)
        .sort((a, b) => (b.certeza ?? 0) - (a.certeza ?? 0)),
    [stats]
  );

  const enviarFeedback = async () => {
    setEnviando(true);
    try {
      await api.feedback({
        regla: fRegla,
        aplicada: fAplicada,
        funciono: fFunciono,
        nota: fNota,
        consulta_id: fConsultaId.trim() ? Number(fConsultaId) : null,
      });
      onToast("Feedback registrado — gracias. Alimenta la certeza empírica de la regla.");
      setFNota("");
      cargar();
    } catch (e) {
      onToast((e as Error).message, true);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="vista">
      <div className="fila" style={{ marginBottom: 4 }}>
        <h1 className="vista-titulo">Analytics</h1>
        <button className="boton-sec" onClick={cargar}>
          <RefreshCw size={13} /> Actualizar
        </button>
      </div>
      <p className="vista-sub">
        Uso de reglas y certeza empírica (suavizado de Laplace sobre el feedback registrado).
        El sistema no aprende solo: acumula evidencia para que el experto refine la base.
      </p>

      {error && <div className="aviso err" style={{ marginBottom: 14 }}>{error}</div>}

      <div className="stats-grid">
        <div className="card">
          <div className="card-titulo">Consultas totales</div>
          <div className="stat-numero">{stats?.total_consultas ?? "—"}</div>
          <div className="stat-sub">registradas en el historial</div>
        </div>
        <div className="card">
          <div className="card-titulo">Disparos de reglas</div>
          <div className="stat-numero">{resumen.disparos}</div>
          <div className="stat-sub">acumulados sobre el historial</div>
        </div>
        <div className="card">
          <div className="card-titulo">Recomendaciones aplicadas</div>
          <div className="stat-numero">{resumen.aplicadas}</div>
          <div className="stat-sub">{resumen.conFeedback} reglas con feedback</div>
        </div>
        <div className="card">
          <div className="card-titulo">Certeza media</div>
          <div className="stat-numero">{resumen.media !== null ? fmtCerteza(resumen.media) : "—"}</div>
          <div className="stat-sub">sobre reglas con resultado conocido</div>
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <div className="card-titulo">Disparos por módulo</div>
          <div className="fila" style={{ alignItems: "center" }}>
            <div style={{ width: 150, height: 150, flexShrink: 0 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={porModulo.filter((m) => m.disparos > 0)}
                    dataKey="disparos"
                    nameKey="modulo"
                    innerRadius={46}
                    outerRadius={68}
                    paddingAngle={3}
                    strokeWidth={0}
                  >
                    {porModulo.filter((m) => m.disparos > 0).map((m) => (
                      <Cell key={m.modulo} fill={MODULOS[m.modulo as keyof typeof MODULOS].color} />
                    ))}
                  </Pie>
                  <Tooltip {...TT_STYLE} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="leyenda" style={{ flex: 1 }}>
              {porModulo.map((m) => (
                <div key={m.modulo} className="leyenda-item">
                  <span className="leyenda-dot" style={{ background: MODULOS[m.modulo].color }} />
                  {m.modulo} · {m.nombre}
                  <b>{m.disparos}</b>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-titulo">Top reglas por disparos</div>
          {topReglas.length === 0 ? (
            <div className="vacio-estado">Sin disparos registrados todavía.</div>
          ) : (
            <div style={{ height: 190 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topReglas} margin={{ top: 4, right: 6, bottom: 0, left: -22 }}>
                  <XAxis dataKey="regla" tick={{ fill: "#8B93A7", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#8B93A7", fontSize: 11 }} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip {...TT_STYLE} cursor={{ fill: "rgba(96,165,250,0.06)" }} />
                  <Bar dataKey="disparos" radius={[6, 6, 0, 0]}>
                    {topReglas.map((r) => (
                      <Cell key={r.regla} fill={r.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <div className="card-titulo">Certeza empírica por regla</div>
          {certezas.length === 0 ? (
            <div className="vacio-estado">
              Sin feedback todavía: la certeza se calcula como (éxitos + 1) / (aplicadas + 2)
              cuando hay resultados conocidos.
            </div>
          ) : (
            certezas.map((s) => (
              <div key={s.clave} className="barra-cert">
                <span className="rn">{s.etiqueta}</span>
                <div className="track">
                  <div
                    className="fill"
                    style={{
                      width: `${Math.round((s.certeza ?? 0) * 100)}%`,
                      background:
                        (s.certeza ?? 0) < 0.45
                          ? "linear-gradient(90deg,#f43f5e,#fb7185)"
                          : undefined,
                    }}
                  />
                </div>
                <span className="pct">{fmtCerteza(s.certeza)}</span>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <div className="card-titulo"><MessageSquareText size={13} /> Registrar feedback</div>
          <div className="form-grid">
            <div className="campo">
              <label>Regla</label>
              <select value={fRegla} onChange={(e) => setFRegla(Number(e.target.value))}>
                {(reglas.length
                  ? reglas
                  : Array.from({ length: 30 }, (_, i) => ({ numero: i + 1, conclusion: "" }))
                ).map((r) => (
                  <option key={r.numero} value={r.numero}>
                    R{r.numero}{r.conclusion ? ` — ${r.conclusion.slice(0, 52)}` : ""}
                  </option>
                ))}
              </select>
            </div>
            <div className="campo">
              <label>Consulta (opcional)</label>
              <input
                value={fConsultaId}
                onChange={(e) => setFConsultaId(e.target.value.replace(/\D/g, ""))}
                placeholder="id de consulta"
                inputMode="numeric"
              />
            </div>
            <div className="campo">
              <label>¿Aplicaste la recomendación?</label>
              <div className="segmented">
                <button type="button" className={fAplicada ? "on-si" : ""} onClick={() => setFAplicada(true)}>Sí</button>
                <button type="button" className={!fAplicada ? "on-no" : ""} onClick={() => setFAplicada(false)}>No</button>
              </div>
            </div>
            <div className="campo">
              <label>¿Funcionó?</label>
              <div className="segmented">
                <button type="button" className={fFunciono === true ? "on-si" : ""} onClick={() => setFFunciono(true)}>Sí</button>
                <button type="button" className={fFunciono === false ? "on-no" : ""} onClick={() => setFFunciono(false)}>No</button>
                <button type="button" className={fFunciono === null ? "on-si" : ""} onClick={() => setFFunciono(null)} style={fFunciono === null ? { borderColor: "var(--blue)", color: "var(--blue)", background: "rgba(96,165,250,0.1)" } : undefined}>Aún no sé</button>
              </div>
            </div>
            <div className="campo full">
              <label>Nota</label>
              <textarea
                value={fNota}
                onChange={(e) => setFNota(e.target.value)}
                placeholder="Contexto del resultado (opcional)…"
              />
            </div>
          </div>
          <div style={{ marginTop: 14, display: "flex", justifyContent: "flex-end" }}>
            <button className="boton-primario" onClick={enviarFeedback} disabled={enviando}>
              <SendHorizonal size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} />
              {enviando ? "Enviando…" : "Enviar feedback"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
