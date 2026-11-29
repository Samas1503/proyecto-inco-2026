import { useCallback, useEffect, useRef, useState } from "react";
import { Menu } from "lucide-react";
import { api } from "./api";
import type { Salud } from "./types";
import Sidebar, { type Vista } from "./components/Sidebar";
import ChatView from "./components/ChatView";
import SessionsView from "./components/SessionsView";
import KnowledgeView from "./components/KnowledgeView";
import AnalyticsView from "./components/AnalyticsView";
import ToolsView from "./components/ToolsView";

const POLL_MS = 30_000;

const VISTAS: Vista[] = ["chat", "sesiones", "knowledge", "analytics", "tools"];

function paramsIniciales(): { vista: Vista; consulta?: string } {
  // Deep-links: ?v=analytics abre una vista; ?q=texto dispara una consulta.
  const p = new URLSearchParams(window.location.search);
  const v = p.get("v") as Vista | null;
  const q = p.get("q")?.trim();
  return { vista: v && VISTAS.includes(v) ? v : "chat", consulta: q || undefined };
}

export default function App() {
  const [inicial] = useState(paramsIniciales);
  const [vista, setVista] = useState<Vista>(inicial.vista);
  const [salud, setSalud] = useState<Salud | null>(null);
  const [menuAbierto, setMenuAbierto] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [ultimaConsultaId, setUltimaConsultaId] = useState<number | undefined>();
  const [toast, setToast] = useState<{ texto: string; error: boolean } | null>(null);
  const toastTimer = useRef<number>(0);

  // Sondeo de /salud cada 30s -> indicador Online/Offline del agente.
  useEffect(() => {
    let vivo = true;
    const chequear = () =>
      api
        .salud()
        .then((s) => vivo && setSalud(s))
        .catch(() => vivo && setSalud(null));
    chequear();
    const t = setInterval(chequear, POLL_MS);
    return () => {
      vivo = false;
      clearInterval(t);
    };
  }, []);

  const mostrarToast = useCallback((texto: string, error = false) => {
    setToast({ texto, error });
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 4200);
  }, []);

  const onConsulta = useCallback((consultaId?: number) => {
    setRefreshKey((k) => k + 1);
    if (consultaId) setUltimaConsultaId(consultaId);
  }, []);

  const cambiar = (v: Vista) => {
    setVista(v);
    setMenuAbierto(false);
  };

  return (
    <div className="app">
      <button
        className="menu-toggle"
        onClick={() => setMenuAbierto((v) => !v)}
        aria-label="Abrir menú"
      >
        <Menu size={18} />
      </button>
      <div
        className={`sidebar-backdrop ${menuAbierto ? "abierta" : ""}`}
        onClick={() => setMenuAbierto(false)}
      />
      <Sidebar vista={vista} onCambiar={cambiar} salud={salud} abierta={menuAbierto} />

      <main className="main">
        {vista === "chat" && (
          <ChatView salud={salud} onConsulta={onConsulta} consultaInicial={inicial.consulta} />
        )}
        {vista === "sesiones" && <SessionsView refreshKey={refreshKey} />}
        {vista === "knowledge" && <KnowledgeView />}
        {vista === "analytics" && (
          <AnalyticsView
            refreshKey={refreshKey}
            ultimaConsultaId={ultimaConsultaId}
            onToast={mostrarToast}
          />
        )}
        {vista === "tools" && <ToolsView salud={salud} />}
      </main>

      {toast && <div className={`toast ${toast.error ? "error" : ""}`}>{toast.texto}</div>}
    </div>
  );
}
