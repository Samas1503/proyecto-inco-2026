/**
 * PresentacionView — slide hero animado para exponer el proyecto.
 *
 * Inspirado en la landing de alwaysdata: gradiente vibrante a todo color,
 * marca arriba a la izquierda, nav decorativa, título grande con palabra
 * acentuada, ilustración central (laptop → nube con rayo → servidores),
 * captions y strip inferior de tecnologías. Todo SVG + CSS inline,
 * sin assets ni fuentes externas.
 *
 * SOLO edición web: la copia local (frontend/, que define
 * window.__SBC_EDICION__ = "local") no registra esta vista — ver
 * edicion.ts, App.tsx y Sidebar.tsx.
 *
 * ┌────────────────────────────────────────────────────────────────────┐
 * │  CÓMO EDITAR LOS TEXTOS PARA LA EXPOSICIÓN                         │
 * │                                                                    │
 * │  Todo el contenido editable vive en el objeto CONTENIDO de abajo:  │
 * │  marca, items de la nav, título/subtítulo, captions de la escena   │
 * │  y el strip de tecnologías. No hace falta tocar el JSX ni el CSS.  │
 * └────────────────────────────────────────────────────────────────────┘
 */

import { useEffect, type CSSProperties } from "react";
import {
  Atom,
  Brain,
  CodeXml,
  Database,
  FileType2,
  Triangle,
  X,
  Zap,
  type LucideIcon,
} from "lucide-react";
import type { Vista } from "./Sidebar";

interface Tecnologia {
  Icon: LucideIcon;
  label: string;
}

interface NavItem {
  label: string;
  /** Si está definida, el item navega a esa vista real del dashboard.
   *  Si se omite, el item es puramente decorativo. */
  vista?: Vista;
}

/* ════════════════════════ CONTENIDO EDITABLE ════════════════════════ */

const CONTENIDO = {
  // Marca arriba a la izquierda.
  marca: "SBC",
  marcaSub: "Inventarios gastronómicos",

  // Nav decorativa del borde superior (nombres de las vistas reales;
  // clickear uno sale del slide y abre esa vista).
  nav: [
    { label: "Chat", vista: "chat" },
    { label: "Knowledge", vista: "knowledge" },
    { label: "Analytics", vista: "analytics" },
    { label: "Tools", vista: "tools" },
  ] as NavItem[],

  // Título grande: la palabra `acento` se resalta con marcador teal.
  tituloPre: "Motor de Inferencia para",
  tituloAcento: "Inventarios",
  tituloPost: "", // opcional, texto después de la palabra acentuada
  subtitulo: "Sistema Basado en el Conocimiento — InCo 2026 · FI-UNJu · Grupo 02",

  // Captions bajo cada extremo de la escena + etiqueta de la nube.
  captionIzq: "Vos: describís la situación",
  captionNube: "30 reglas · 66 proposiciones",
  captionDer: "El motor: infiere, explica, aprende",

  // Strip inferior de tecnologías (ícono lucide + etiqueta).
  tecnologias: [
    { Icon: CodeXml, label: "Python" },
    { Icon: Brain, label: "experta" },
    { Icon: Zap, label: "FastAPI" },
    { Icon: Atom, label: "React" },
    { Icon: FileType2, label: "TypeScript" },
    { Icon: Database, label: "SQLite · Neon" },
    { Icon: Triangle, label: "Vercel" },
  ] as Tecnologia[],

  salir: "Salir", // botón superior derecho (también cierra con Esc)
};

/* ════════════════════ FIN DEL CONTENIDO EDITABLE ════════════════════ */

/** Delay de entrada escalonada: style={d(140)} → --d: 140ms. */
const d = (ms: number) => ({ "--d": `${ms}ms` }) as CSSProperties;

// Recorrido animado de las líneas laptop → nube → servidores.
// Se repiten: una como base tenue, otra como trazo punteado que fluye
// (dashoffset) y otra como guía invisible para los paquetes (SMIL).
const PATH_IZQ = "M 282 218 C 380 218, 430 172, 505 168";
const PATH_DER = "M 655 168 C 745 168, 800 206, 885 210";

interface Props {
  onSalir: () => void; // volver a la vista previa del shell
  onIrA: (v: Vista) => void; // nav decorativa → vista real
}

export default function PresentacionView({ onSalir, onIrA }: Props) {
  // Esc cierra el slide y vuelve al dashboard.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onSalir();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onSalir]);

  return (
    <div className="slide" role="region" aria-label="Slide de presentación del sistema experto">
      {/* ── barra superior: marca + nav decorativa + salir ── */}
      <header className="slide-top slide-reveal" style={d(0)}>
        <div className="slide-marca">
          <span className="slide-logo" aria-hidden>
            🍽️
          </span>
          <span className="slide-marca-txt">
            <b>{CONTENIDO.marca}</b>
            <small>{CONTENIDO.marcaSub}</small>
          </span>
        </div>

        <nav className="slide-nav" aria-label="Secciones">
          {CONTENIDO.nav.map((n) =>
            n.vista ? (
              <button key={n.label} type="button" onClick={() => onIrA(n.vista as Vista)}>
                {n.label}
              </button>
            ) : (
              <span key={n.label}>{n.label}</span>
            )
          )}
        </nav>

        <button
          type="button"
          className="slide-salir"
          onClick={onSalir}
          title="Volver al dashboard (Esc)"
        >
          <X size={14} /> {CONTENIDO.salir}
        </button>
      </header>

      {/* ── hero: título + subtítulo + escena ── */}
      <div className="slide-hero">
        <h1 style={d(140)} className="slide-reveal">
          {CONTENIDO.tituloPre} <span className="slide-acento">{CONTENIDO.tituloAcento}</span>
          {CONTENIDO.tituloPost ? ` ${CONTENIDO.tituloPost}` : ""}
        </h1>
        <p className="slide-sub slide-reveal" style={d(280)}>
          {CONTENIDO.subtitulo}
        </p>

        <svg
          className="slide-escena"
          viewBox="0 0 1160 400"
          aria-hidden
          role="presentation"
        >
          <defs>
            {/* halo teal/violeta detrás de la nube */}
            <radialGradient id="presGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#2dd4bf" stopOpacity="0.5" />
              <stop offset="55%" stopColor="#8b5cf6" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="presPantalla" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#312e81" />
              <stop offset="100%" stopColor="#1e1b4b" />
            </linearGradient>
            <linearGradient id="presNube" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ffffff" />
              <stop offset="100%" stopColor="#ddd6fe" />
            </linearGradient>
          </defs>

          {/* chispas decorativas flotando */}
          <g className="slide-reveal" style={d(950)}>
            <circle className="slide-chispa" cx="368" cy="108" r="3" />
            <circle className="slide-chispa" cx="742" cy="96" r="2.4" style={{ animationDelay: "-1.4s" }} />
            <circle className="slide-chispa" cx="452" cy="300" r="2.6" style={{ animationDelay: "-2.6s" }} />
            <circle className="slide-chispa" cx="712" cy="296" r="3" style={{ animationDelay: "-0.9s" }} />
            <circle className="slide-chispa" cx="1088" cy="120" r="2.4" style={{ animationDelay: "-3.4s" }} />
            <circle className="slide-chispa" cx="80" cy="140" r="2.4" style={{ animationDelay: "-2s" }} />
          </g>

          {/* líneas de conexión: base + trazo que fluye + paquetes */}
          <g className="slide-reveal" style={d(640)}>
            <path className="slide-linea" d={PATH_IZQ} />
            <path className="slide-linea" d={PATH_DER} />
            <path className="slide-flujo" d={PATH_IZQ} />
            <path className="slide-flujo" d={PATH_DER} />
            <circle className="slide-pkt" r="4.2">
              <animateMotion dur="2.6s" repeatCount="indefinite" path={PATH_IZQ} />
            </circle>
            <circle className="slide-pkt" r="3.4">
              <animateMotion dur="2.6s" begin="1.3s" repeatCount="indefinite" path={PATH_IZQ} />
            </circle>
            <circle className="slide-pkt v" r="4.2">
              <animateMotion dur="2.9s" begin="0.5s" repeatCount="indefinite" path={PATH_DER} />
            </circle>
          </g>

          {/* ── laptop / usuaria (izquierda) ── */}
          <g className="slide-reveal" style={d(400)}>
            <g className="pres-lev">
              <ellipse className="slide-sombra" cx="196" cy="322" rx="102" ry="10" />
              {/* pantalla con un chat */}
              <rect className="slide-pantalla" x="112" y="150" width="168" height="118" rx="10" />
              <rect x="120" y="158" width="152" height="102" rx="6" fill="url(#presPantalla)" />
              <circle className="slide-td" cx="131" cy="167" r="2.2" />
              <circle className="slide-td" cx="139" cy="167" r="2.2" style={{ animationDelay: "-0.5s" }} />
              <circle className="slide-td" cx="147" cy="167" r="2.2" style={{ animationDelay: "-1s" }} />
              {/* burbujas del chat */}
              <rect className="slide-b-user" x="168" y="180" width="92" height="16" rx="8" />
              <rect className="slide-b-agente" x="132" y="202" width="80" height="16" rx="8" />
              <rect className="slide-b-user d2" x="196" y="224" width="64" height="16" rx="8" />
              {/* typing dots */}
              <circle className="slide-td" cx="138" cy="250" r="2.6" />
              <circle className="slide-td" cx="147" cy="250" r="2.6" style={{ animationDelay: "-0.4s" }} />
              <circle className="slide-td" cx="156" cy="250" r="2.6" style={{ animationDelay: "-0.8s" }} />
              {/* base del teclado */}
              <path className="slide-base" d="M 96 268 L 296 268 L 320 294 L 72 294 Z" />
              <rect className="slide-trackpad" x="172" y="276" width="48" height="7" rx="3.5" />
            </g>
          </g>

          {/* ── nube con rayo: el motor de inferencia (centro) ── */}
          <g className="slide-reveal" style={d(520)}>
            <g className="pres-lev mid">
              <ellipse className="slide-glow" cx="580" cy="165" rx="138" ry="82" fill="url(#presGlow)" />
              <g className="slide-nube">
                <circle cx="544" cy="152" r="34" />
                <circle cx="582" cy="128" r="46" />
                <circle cx="628" cy="154" r="32" />
                <rect x="512" y="152" width="148" height="50" rx="25" />
              </g>
              {/* rayo = inferencia en marcha */}
              <path
                className="slide-rayo"
                d="M 594 116 L 556 168 L 580 168 L 564 212 L 614 152 L 588 152 L 608 116 Z"
              />
              {/* etiqueta bajo la nube */}
              <g className="slide-tag">
                <rect x="483" y="224" width="194" height="27" rx="13.5" />
                <text x="580" y="242" textAnchor="middle">
                  {CONTENIDO.captionNube}
                </text>
              </g>
            </g>
          </g>

          {/* ── stack de servidores: base de conocimiento (derecha) ── */}
          <g className="slide-reveal" style={d(660)}>
            <g className="pres-lev b">
              <ellipse className="slide-sombra" cx="968" cy="322" rx="102" ry="10" />
              {[0, 1, 2].map((i) => (
                <g key={i}>
                  <rect className="slide-server" x="888" y={170 + i * 46} width="160" height="40" rx="9" />
                  <circle className={`slide-led l${i}`} cx="906" cy={190 + i * 46} r="3.4" />
                  <circle className="slide-led v" cx="918" cy={190 + i * 46} r="3.4" style={{ animationDelay: `${-0.3 - i * 0.25}s` }} />
                  <rect className="slide-slot" x="938" y={182 + i * 46} width="70" height="5" rx="2.5" />
                  <rect className="slide-slot dim" x="938" y={193 + i * 46} width="48" height="5" rx="2.5" />
                  <rect className="slide-slot" x="1026" y={183 + i * 46} width="8" height="14" rx="4" />
                </g>
              ))}
            </g>
          </g>

          {/* captions bajo los extremos */}
          <g className="slide-reveal" style={d(800)}>
            <text className="slide-caption" x="196" y="352" textAnchor="middle">
              {CONTENIDO.captionIzq}
            </text>
            <text className="slide-caption" x="968" y="352" textAnchor="middle">
              {CONTENIDO.captionDer}
            </text>
          </g>
        </svg>
      </div>

      {/* ── strip inferior de tecnologías ── */}
      <footer className="slide-strip slide-reveal" style={d(920)}>
        {CONTENIDO.tecnologias.map(({ Icon, label }) => (
          <span className="slide-tech" key={label}>
            <Icon size={14} strokeWidth={2} />
            {label}
          </span>
        ))}
      </footer>

      {/* indicador de scroll/mouse (decorativo) */}
      <div className="slide-mouse slide-reveal" style={d(1100)} aria-hidden>
        <span className="rueda" />
      </div>
    </div>
  );
}
