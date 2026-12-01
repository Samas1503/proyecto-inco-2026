import {
  BarChart3,
  BookOpen,
  History,
  MessageSquare,
  PanelLeftClose,
  Presentation,
  Terminal,
  Wrench,
  X,
} from "lucide-react";
import type { Salud } from "../types";
import { ES_EDICION_LOCAL } from "../edicion";

export type Vista =
  | "chat"
  | "terminal"
  | "sesiones"
  | "knowledge"
  | "analytics"
  | "tools"
  | "presentacion";

const NAV_PRINCIPAL: { id: Vista; label: string; Icon: typeof MessageSquare }[] = [
  { id: "chat", label: "Chat", Icon: MessageSquare },
  { id: "terminal", label: "Terminal", Icon: Terminal },
  { id: "sesiones", label: "Sesiones", Icon: History },
  { id: "knowledge", label: "Knowledge", Icon: BookOpen },
];

const NAV_SECUNDARIO: { id: Vista; label: string; Icon: typeof MessageSquare }[] = [
  { id: "analytics", label: "Analytics", Icon: BarChart3 },
  { id: "tools", label: "Tools", Icon: Wrench },
  // El slide de presentación solo existe en la edición web:
  // la copia local (window.__SBC_EDICION__ === "local") no lo lista.
  ...(ES_EDICION_LOCAL
    ? []
    : [{ id: "presentacion" as Vista, label: "Presentación", Icon: Presentation }]),
];

interface Props {
  vista: Vista;
  onCambiar: (v: Vista) => void;
  salud: Salud | null;
  abierta: boolean; // apertura como overlay en mobile
  oculta: boolean; // colapso total en desktop
  onOcultar: () => void;
  onCerrar: () => void; // cierre del drawer mobile (X dentro de la sidebar)
}

export default function Sidebar({ vista, onCambiar, salud, abierta, oculta, onOcultar, onCerrar }: Props) {
  const online = salud?.estado === "ok";
  return (
    <aside className={`sidebar ${abierta ? "abierta" : ""} ${oculta ? "oculta" : ""}`}>
      <div className="sidebar-brand">
        <div className="brand-avatar">🍽️</div>
        <div>
          <div className="brand-name">SBC</div>
          <div className="brand-sub">Inventarios gastronómicos</div>
        </div>
        <button
          type="button"
          className="icon-btn sidebar-close"
          onClick={onOcultar}
          title="Ocultar menú"
          aria-label="Ocultar menú"
        >
          <PanelLeftClose size={15} />
        </button>
        {/* Cierre del drawer en mobile: la hamburguesa se desvanece al
            abrir, así que el X vive dentro de la propia sidebar. */}
        <button
          type="button"
          className="icon-btn drawer-close"
          onClick={onCerrar}
          title="Cerrar menú"
          aria-label="Cerrar menú"
        >
          <X size={16} />
        </button>
      </div>

      {NAV_PRINCIPAL.map(({ id, label, Icon }) => (
        <button
          key={id}
          className={`nav-item ${vista === id ? "activo" : ""}`}
          onClick={() => onCambiar(id)}
        >
          <Icon size={17} strokeWidth={1.9} />
          {label}
        </button>
      ))}

      <div className="nav-divider" />

      {NAV_SECUNDARIO.map(({ id, label, Icon }) => (
        <button
          key={id}
          className={`nav-item ${vista === id ? "activo" : ""}`}
          onClick={() => onCambiar(id)}
        >
          <Icon size={17} strokeWidth={1.9} />
          {label}
        </button>
      ))}

      <div className="sidebar-foot">
        <div className="estado-mini">
          <span className={`punto ${online ? "on" : "off"}`} />
          {online ? `Motor ${salud?.motor ?? ""} · v${salud?.version ?? "?"}` : "Motor sin conexión"}
        </div>
        <div>{online ? `${salud?.reglas ?? 30} reglas · 66 proposiciones` : "API en :8000"}</div>
        <div>InCo 2026 · FI-UNJu</div>
      </div>
    </aside>
  );
}
