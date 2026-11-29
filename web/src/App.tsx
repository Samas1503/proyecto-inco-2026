import { useCallback, useEffect, useRef, useState } from "react";
import { Menu, PanelLeftOpen, PanelRight, PanelRightOpen } from "lucide-react";
import { api } from "./api";
import type { Salud } from "./types";
import Sidebar, { type Vista } from "./components/Sidebar";
import ChatView from "./components/ChatView";
import SessionsView from "./components/SessionsView";
import KnowledgeView from "./components/KnowledgeView";
import AnalyticsView from "./components/AnalyticsView";
import ToolsView from "./components/ToolsView";
import PresentacionView from "./components/PresentacionView";
import { ES_EDICION_LOCAL } from "./edicion";

const POLL_MS = 30_000;

const VISTAS_BASE: Vista[] = ["chat", "sesiones", "knowledge", "analytics", "tools"];
// "presentacion" solo existe en la edición web: en la copia local ni se
// registra — el deep-link ?v=presentacion cae a la vista por defecto.
const VISTAS: Vista[] = ES_EDICION_LOCAL
  ? VISTAS_BASE
  : [...VISTAS_BASE, "presentacion"];

// Persistencia del colapso de sidebar/panel entre recargas.
const LS_SIDEBAR = "sbc.sidebar.oculta";
const LS_PANEL = "sbc.panel.oculto";

function leerFlagLS(clave: string): boolean {
  try {
    return localStorage.getItem(clave) === "1";
  } catch {
    return false;
  }
}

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
  // Colapso de los paneles del shell (persistido en localStorage).
  const [sidebarOculta, setSidebarOculta] = useState(() => leerFlagLS(LS_SIDEBAR));
  const [panelOculto, setPanelOculto] = useState(() => leerFlagLS(LS_PANEL));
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

  // Esc cierra el drawer de la sidebar (solo existe abierto en mobile).
  useEffect(() => {
    if (!menuAbierto) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenuAbierto(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [menuAbierto]);

  // Persistir el colapso de los paneles.
  useEffect(() => {
    try {
      localStorage.setItem(LS_SIDEBAR, sidebarOculta ? "1" : "0");
    } catch {}
  }, [sidebarOculta]);

  useEffect(() => {
    try {
      localStorage.setItem(LS_PANEL, panelOculto ? "1" : "0");
    } catch {}
  }, [panelOculto]);

  const mostrarToast = useCallback((texto: string, error = false) => {
    setToast({ texto, error });
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 4200);
  }, []);

  const onConsulta = useCallback((consultaId?: number) => {
    setRefreshKey((k) => k + 1);
    if (consultaId) setUltimaConsultaId(consultaId);
  }, []);

  // Última vista del shell antes de entrar al slide: "Salir"/Esc vuelve ahí.
  const vistaPrevia = useRef<Vista>(inicial.vista !== "presentacion" ? inicial.vista : "chat");

  const cambiar = (v: Vista) => {
    if (v !== "presentacion") vistaPrevia.current = v;
    setVista(v);
    setMenuAbierto(false);
  };

  const fabSidebarVisible = sidebarOculta;
  const fabPanelVisible = panelOculto || vista !== "chat";
  const fabPanelDeshabilitado = vista !== "chat";

  // Slide de presentación: full-bleed, sin sidebar ni panel derecho.
  // Al salir (botón, Esc o nav) el shell vuelve a la vista previa.
  if (vista === "presentacion" && !ES_EDICION_LOCAL) {
    return (
      <div className="app modo-presentacion">
        <PresentacionView onSalir={() => cambiar(vistaPrevia.current)} onIrA={cambiar} />
      </div>
    );
  }

  return (
    <div
      className={`app ${sidebarOculta ? "sidebar-oculta" : ""} ${panelOculto ? "panel-oculto" : ""} ${menuAbierto ? "menu-abierto" : ""}`}
    >
      <button
        className="menu-toggle"
        onClick={() => setMenuAbierto((v) => !v)}
        aria-label={menuAbierto ? "Cerrar menú" : "Abrir menú"}
        /* abierto: queda invisible bajo el drawer; no debe recibir foco */
        tabIndex={menuAbierto ? -1 : 0}
        aria-hidden={menuAbierto}
      >
        <Menu size={18} />
      </button>
      <div
        className={`sidebar-backdrop ${menuAbierto ? "abierta" : ""}`}
        onClick={() => setMenuAbierto(false)}
      />
      <Sidebar
        vista={vista}
        onCambiar={cambiar}
        salud={salud}
        abierta={menuAbierto}
        oculta={sidebarOculta}
        onOcultar={() => setSidebarOculta(true)}
        onCerrar={() => setMenuAbierto(false)}
      />

      <main className="main">
        {/* Reapertura del menú lateral: queda flotando cuando la sidebar está oculta. */}
        <button
          type="button"
          className={`fab-toggle fab-izq ${fabSidebarVisible ? "visible" : ""}`}
          onClick={() => setSidebarOculta(false)}
          title="Mostrar menú"
          aria-label="Mostrar menú"
          aria-hidden={!fabSidebarVisible}
          tabIndex={fabSidebarVisible ? 0 : -1}
        >
          <PanelLeftOpen size={17} />
        </button>
        {/* Reapertura del panel derecho: en vistas sin panel queda deshabilitado. */}
        <button
          type="button"
          className={`fab-toggle fab-der ${fabPanelVisible ? "visible" : ""}`}
          onClick={() => setPanelOculto(false)}
          disabled={fabPanelDeshabilitado}
          title={
            fabPanelDeshabilitado
              ? "El panel solo está disponible en la vista de chat"
              : "Mostrar panel"
          }
          aria-label="Mostrar panel"
          aria-hidden={!fabPanelVisible}
          tabIndex={fabPanelVisible && !fabPanelDeshabilitado ? 0 : -1}
        >
          {fabPanelDeshabilitado ? <PanelRight size={17} /> : <PanelRightOpen size={17} />}
        </button>

        {vista === "chat" && (
          <ChatView
            salud={salud}
            onConsulta={onConsulta}
            consultaInicial={inicial.consulta}
            panelOculto={panelOculto}
            onOcultarPanel={() => setPanelOculto(true)}
          />
        )}
        {vista === "sesiones" && <SessionsView refreshKey={refreshKey} />}
        {vista === "knowledge" && <KnowledgeView onToast={mostrarToast} />}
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
