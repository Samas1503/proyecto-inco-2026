/**
 * Sesiones: historial de consultas del motor (GET /historial).
 * Tabla con fecha, fuente, texto, hechos iniciales y reglas disparadas.
 */

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api } from "../api";
import type { Historial } from "../types";
import { fmtFechaHora } from "../domain";

interface Props {
  refreshKey: number;
}

export default function SessionsView({ refreshKey }: Props) {
  const [hist, setHist] = useState<Historial | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  const cargar = useCallback(() => {
    setCargando(true);
    api
      .historial(50)
      .then((h) => {
        setHist(h);
        setError(null);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setCargando(false));
  }, []);

  useEffect(cargar, [cargar, refreshKey]);

  return (
    <div className="vista">
      <div className="fila" style={{ marginBottom: 4 }}>
        <h1 className="vista-titulo">Sesiones</h1>
        <button className="boton-sec" onClick={cargar} disabled={cargando}>
          <RefreshCw size={13} /> Actualizar
        </button>
      </div>
      <p className="vista-sub">
        Historial persistente de consultas al motor (SQLite). Cada consulta registra hechos
        iniciales y reglas disparadas — es la memoria empírica del sistema.
      </p>

      {error && <div className="aviso err" style={{ marginBottom: 14 }}>{error}</div>}
      {cargando && <div className="cargando"><div className="spinner" /> Cargando historial…</div>}

      {!cargando && !error && (hist?.consultas.length ?? 0) === 0 && (
        <div className="vacio-estado card">Todavía no hay consultas registradas. Hacé la primera desde el Chat.</div>
      )}

      {!cargando && (hist?.consultas.length ?? 0) > 0 && (
        <div className="tabla-wrap">
          <table className="tabla">
            <thead>
              <tr>
                <th style={{ width: 50 }}>#</th>
                <th style={{ width: 150 }}>Fecha</th>
                <th style={{ width: 90 }}>Fuente</th>
                <th>Consulta</th>
                <th style={{ width: 190 }}>Hechos</th>
                <th style={{ width: 150 }}>Reglas</th>
              </tr>
            </thead>
            <tbody>
              {hist!.consultas.map((c) => (
                <tr key={c.id}>
                  <td className="stat-sub">{c.id}</td>
                  <td>{fmtFechaHora(c.ts)}</td>
                  <td>
                    <span className={`chip ${c.fuente === "texto" ? "chip-violet" : c.fuente === "caso" ? "chip-amber" : "chip-blue"}`}>
                      {c.fuente || "—"}
                    </span>
                  </td>
                  <td style={{ color: "var(--muted)" }}>{c.texto || "—"}</td>
                  <td>
                    <div className="codigos">
                      {c.iniciales.map((i) => (
                        <span key={i} className="chip chip-codigo">{i}</span>
                      ))}
                    </div>
                  </td>
                  <td>
                    <div className="codigos">
                      {c.reglas.map((r) =>
                        typeof r === "number" ? (
                          <span key={r} className="chip">R{r}</span>
                        ) : (
                          <span key={r} className="chip chip-violet" title="Regla custom del usuario">
                            R_{r}
                          </span>
                        )
                      )}
                      {c.reglas.length === 0 && <span className="stat-sub">—</span>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
