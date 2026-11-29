/**
 * Panel derecho del chat: cards de stats como en la referencia —
 * agente/estado, consultas totales con sparkline, donut de reglas por módulo.
 * Se recarga cuando cambia `refreshKey` (tras cada consulta).
 */

import { useEffect, useMemo, useState } from "react";
import { Area, AreaChart, Cell, Pie, PieChart, ResponsiveContainer } from "recharts";
import { Activity, Cpu, PanelRightClose, PieChart as PieIcon, X } from "lucide-react";
import { api } from "../api";
import type { Estadisticas, Historial, Salud } from "../types";
import { MODULOS, MODULO_ORDEN, moduloDeRegla } from "../domain";

interface Props {
  salud: Salud | null;
  refreshKey: number;
  oculto: boolean; // colapso del panel en desktop (estado persistido del shell)
  abierto: boolean; // apertura como drawer overlay en mobile
  onOcultar: () => void; // colapso desktop
  onCerrar: () => void; // cierre del drawer mobile (X dentro del panel)
}

function sparklineDesde(hist: Historial | null): { dia: string; n: number }[] {
  // Consultas por día, últimos 14 días (sparkline de actividad).
  const dias = 14;
  const ahora = new Date();
  const buckets = new Map<string, number>();
  const etiquetas: string[] = [];
  for (let i = dias - 1; i >= 0; i--) {
    const d = new Date(ahora);
    d.setDate(ahora.getDate() - i);
    const k = d.toISOString().slice(0, 10);
    buckets.set(k, 0);
    etiquetas.push(k);
  }
  for (const c of hist?.consultas ?? []) {
    const k = new Date(c.ts * 1000).toISOString().slice(0, 10);
    if (buckets.has(k)) buckets.set(k, (buckets.get(k) ?? 0) + 1);
  }
  return etiquetas.map((k) => ({ dia: k.slice(5), n: buckets.get(k) ?? 0 }));
}

export default function PanelDerecho({ salud, refreshKey, oculto, abierto, onOcultar, onCerrar }: Props) {
  const [stats, setStats] = useState<Estadisticas | null>(null);
  const [hist, setHist] = useState<Historial | null>(null);
  const online = salud?.estado === "ok";

  useEffect(() => {
    let vivo = true;
    api.estadisticas().then((s) => vivo && setStats(s)).catch(() => {});
    api.historial(100).then((h) => vivo && setHist(h)).catch(() => {});
    return () => {
      vivo = false;
    };
  }, [refreshKey]);

  const porModulo = useMemo(() => {
    const acc: Record<string, number> = { A: 0, B: 0, C: 0, D: 0, E: 0 };
    for (const [num, s] of Object.entries(stats?.reglas ?? {})) {
      // claves custom ("C3") no pertenecen a ningún módulo: se saltean
      if (!Number.isFinite(Number(num))) continue;
      acc[moduloDeRegla(Number(num))] += s.disparos;
    }
    return MODULO_ORDEN.map((m) => ({ modulo: m, nombre: MODULOS[m].nombre, disparos: acc[m] }));
  }, [stats]);

  const totalDisparos = porModulo.reduce((a, m) => a + m.disparos, 0);
  const spark = useMemo(() => sparklineDesde(hist), [hist]);
  const hoy = spark.length ? spark[spark.length - 1].n : 0;
  const totalConsultas = stats?.total_consultas ?? hist?.consultas.length ?? 0;

  return (
    <div className={`panel-der ${oculto ? "oculto" : ""} ${abierto ? "abierto" : ""}`}>
      <div className="panel-toolbar">
        {/* Cierre del drawer en mobile: espejo del X de la sidebar
            (el fab que lo abre se desvanece al abrirse). */}
        <button
          type="button"
          className="icon-btn drawer-close"
          onClick={onCerrar}
          title="Cerrar panel"
          aria-label="Cerrar panel"
        >
          <X size={16} />
        </button>
        {/* Colapso inline: solo desktop (en mobile lo oculta el CSS). */}
        <button
          type="button"
          className="icon-btn panel-close"
          onClick={onOcultar}
          title="Ocultar panel"
          aria-label="Ocultar panel"
        >
          <PanelRightClose size={15} />
        </button>
      </div>

      <div className="card">
        <div className="card-titulo"><Cpu size={13} /> Agente</div>
        <div className="fila">
          <div>
            <div className={`agente-estado ${online ? "on" : "off"}`} style={{ fontWeight: 600 }}>
              <span className={`punto ${online ? "on" : "off"}`} />
              {online ? "En línea" : "Sin conexión"}
            </div>
            <div className="stat-sub" style={{ marginTop: 4 }}>
              {online ? `${salud?.motor} · v${salud?.version}` : "api :8000"}
            </div>
          </div>
          <div style={{ textAlign: "right" }}>
            <div className="stat-numero">{salud?.reglas ?? "—"}</div>
            <div className="stat-sub">reglas</div>
          </div>
        </div>
        <div className="modulos-mini" style={{ marginTop: 12 }}>
          {MODULO_ORDEN.map((m) => (
            <span
              key={m}
              className="modulo-dot"
              title={`Módulo ${m}: ${MODULOS[m].nombre} (R${MODULOS[m].rango[0]}–R${MODULOS[m].rango[1]})`}
              style={{ color: MODULOS[m].color, borderColor: MODULOS[m].color, background: `${MODULOS[m].color}1a` }}
            >
              {m}
            </span>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-titulo"><Activity size={13} /> Consultas</div>
        <div className="fila">
          <div className="stat-numero">{totalConsultas.toLocaleString("es-AR")}</div>
          <span className="stat-delta">+{hoy} hoy</span>
        </div>
        <div style={{ height: 64, marginTop: 8 }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={spark} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
              <defs>
                <linearGradient id="spark" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#34D399" stopOpacity={0.45} />
                  <stop offset="100%" stopColor="#34D399" stopOpacity={0} />
                </linearGradient>
              </defs>
              <Area type="monotone" dataKey="n" stroke="#34D399" strokeWidth={2} fill="url(#spark)" isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="stat-sub">últimos 14 días</div>
      </div>

      <div className="card">
        <div className="card-titulo"><PieIcon size={13} /> Reglas disparadas</div>
        <div className="fila" style={{ alignItems: "center" }}>
          <div style={{ width: 118, height: 118, flexShrink: 0 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={porModulo.filter((m) => m.disparos > 0)}
                  dataKey="disparos"
                  nameKey="modulo"
                  innerRadius={36}
                  outerRadius={54}
                  paddingAngle={3}
                  strokeWidth={0}
                  isAnimationActive={false}
                >
                  {porModulo.filter((m) => m.disparos > 0).map((m) => (
                    <Cell key={m.modulo} fill={MODULOS[m.modulo as keyof typeof MODULOS].color} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="leyenda" style={{ flex: 1 }}>
            {porModulo.map((m) => (
              <div key={m.modulo} className="leyenda-item">
                <span className="leyenda-dot" style={{ background: MODULOS[m.modulo].color }} />
                {m.modulo} · {m.nombre}
                <b>{totalDisparos ? Math.round((m.disparos / totalDisparos) * 100) : 0}%</b>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
