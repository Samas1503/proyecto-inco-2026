/**
 * Terminal: simulación del REPL `sbc` dentro del dashboard.
 *
 * Ventana tipo terminal real: fondo más oscuro que el shell, monospace,
 * prompt `sbc>` teal, cursor bloque parpadeante, scrollback con scroll
 * horizontal para líneas largas (una terminal no rompe líneas, scrollea),
 * historial ↑/↓, Ctrl+L/`clear` limpia la pantalla sin tocar el estado.
 *
 * La lógica de comandos vive en ../terminal.ts (puerto fiel de repl.py +
 * cli.py). La salida se revela línea a línea en bloques largos (<1s total:
 * se siente terminal, no lentitud).
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { CircleHelp, Eraser, TerminalSquare } from "lucide-react";
import { api } from "../api";
import type { Salud } from "../types";
import {
  ejecutarComando,
  lineasBanner,
  nuevaSesion,
  PROMPT,
  type CtxTerm,
  type Linea,
  type SesionTerm,
} from "../terminal";

interface Props {
  salud: Salud | null;
}

interface TermLinea {
  id: number;
  segs: Linea;
}

// Revelado línea a línea: bloques cortos instantáneos; largos en ~650ms máx.
const UMBRAL_REVEAL = 12;
const TICK_MS = 26;
const PRESUPUESTO_MS = 650;

// Ids de líneas del scrollback (módulo: sobrevive a los remontes de StrictMode).
let idSeq = 0;

export default function TerminalView({ salud }: Props) {
  // Banner inicial en el initializer (StrictMode lo re-ejecuta con igual
  // contenido; en un useEffect duplicaría las líneas por el doble montaje).
  const [lineas, setLineas] = useState<TermLinea[]>(() =>
    lineasBanner().map((segs) => ({ id: ++idSeq, segs }))
  );
  const [valor, setValor] = useState("");
  const [cursorIdx, setCursorIdx] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [listo, setListo] = useState(false); // diccionario + reglas cargados

  const sesionRef = useRef<SesionTerm>(nuevaSesion());
  const ctxRef = useRef<CtxTerm>({ props: null, reglas: null });
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const seguirRef = useRef(true); // auto-scroll solo si está pegado al fondo
  const busyRef = useRef(false);
  const colaRef = useRef<string[]>([]);
  const histRef = useRef<string[]>([]);
  const histIdxRef = useRef(-1); // -1: no navegando
  const borradorRef = useRef("");

  const siguienteId = () => ++idSeq;

  // ------------------------------------------------------------------
  // Carga inicial: diccionario + catálogo (misma data que Knowledge)
  // ------------------------------------------------------------------
  useEffect(() => {
    let vivo = true;
    Promise.allSettled([api.proposiciones(), api.reglas()]).then(([p, r]) => {
      if (!vivo) return;
      ctxRef.current.props = p.status === "fulfilled" ? p.value : null;
      ctxRef.current.reglas = r.status === "fulfilled" ? r.value : null;
      setListo(true);
    });
    return () => {
      vivo = false;
    };
  }, []);

  // ------------------------------------------------------------------
  // Scrollback: append instantáneo o con reveal
  // ------------------------------------------------------------------
  const agregar = useCallback((nuevas: Linea[], instantaneo = false) => {
    const aLineas = (ls: Linea[]) => ls.map((segs) => ({ id: siguienteId(), segs }));
    if (instantaneo || nuevas.length <= UMBRAL_REVEAL) {
      setLineas((prev) => [...prev, ...aLineas(nuevas)]);
      return Promise.resolve();
    }
    // Reveal progresivo: reparte las líneas en ticks dentro del presupuesto.
    const ticks = Math.ceil(PRESUPUESTO_MS / TICK_MS);
    const porTick = Math.ceil(nuevas.length / ticks);
    return new Promise<void>((resolve) => {
      let i = 0;
      const paso = () => {
        const tanda = nuevas.slice(i, i + porTick);
        i += porTick;
        setLineas((prev) => [...prev, ...aLineas(tanda)]);
        if (i < nuevas.length) window.setTimeout(paso, TICK_MS);
        else resolve();
      };
      paso();
    });
  }, []);

  // ------------------------------------------------------------------
  // Ejecución: echo del comando + salida (con cola mientras haya trabajo)
  // ------------------------------------------------------------------
  const drenar = useCallback(async () => {
    busyRef.current = true;
    setOcupado(true);
    try {
      while (colaRef.current.length) {
        const cmd = colaRef.current.shift()!;
        await agregar([ln2seg(cmd)], true); // echo inmediato, como toda terminal
        const salida = await ejecutarComando(sesionRef.current, cmd, ctxRef.current);
        if (salida.limpiar) {
          setLineas([]);
        } else if (salida.lineas.length) {
          await agregar(salida.lineas);
        }
      }
    } finally {
      busyRef.current = false;
      setOcupado(false);
    }
  }, [agregar]);

  const ejecutar = useCallback(
    (cmd: string) => {
      colaRef.current.push(cmd);
      if (!busyRef.current) void drenar();
    },
    [drenar]
  );

  // Auto-scroll: sigue el fondo salvo que el usuario haya scrolleado hacia arriba.
  useEffect(() => {
    const el = scrollRef.current;
    if (el && seguirRef.current) el.scrollTop = el.scrollHeight;
  }, [lineas, ocupado]);

  const onScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    seguirRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  };

  // ------------------------------------------------------------------
  // Entrada: historial, Ctrl+L, Enter
  // ------------------------------------------------------------------
  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const cmd = valor.trim();
      if (cmd) {
        const hist = histRef.current;
        if (hist[hist.length - 1] !== cmd) hist.push(cmd);
        ejecutar(cmd);
      }
      histIdxRef.current = -1;
      borradorRef.current = "";
      setValor("");
      setCursorIdx(0);
      seguirRef.current = true; // Enter vuelve a anclar al fondo
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      const hist = histRef.current;
      if (!hist.length) return;
      if (histIdxRef.current === -1) {
        borradorRef.current = valor;
        histIdxRef.current = hist.length - 1;
      } else if (histIdxRef.current > 0) {
        histIdxRef.current -= 1;
      }
      setValor(hist[histIdxRef.current]);
      setCursorIdx(hist[histIdxRef.current].length);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      const hist = histRef.current;
      if (histIdxRef.current === -1) return;
      if (histIdxRef.current < hist.length - 1) {
        histIdxRef.current += 1;
        setValor(hist[histIdxRef.current]);
        setCursorIdx(hist[histIdxRef.current].length);
      } else {
        histIdxRef.current = -1;
        setValor(borradorRef.current);
        setCursorIdx(borradorRef.current.length);
      }
    } else if (e.key === "l" && e.ctrlKey) {
      e.preventDefault();
      setLineas([]); // limpia pantalla; el estado (sesión) se conserva
    } else if (e.key === "Escape") {
      (e.target as HTMLInputElement).blur();
    }
  };

  const syncCursor = (el: HTMLInputElement) =>
    setCursorIdx(el.selectionStart ?? el.value.length);

  // ------------------------------------------------------------------
  // Cursor visible: en scrollbacks anchos el texto del comando puede
  // salirse del viewport; se scrollea en X hasta la posición del cursor.
  // ------------------------------------------------------------------
  const probeRef = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const scroll = scrollRef.current;
    const probe = probeRef.current;
    if (!scroll || !probe || scroll.scrollWidth <= scroll.clientWidth) return;
    const charW = probe.getBoundingClientRect().width;
    if (!charW) return;
    const cursorX = (PROMPT.length + cursorIdx) * charW + 16; // + padding
    const margen = charW * 4;
    if (cursorX > scroll.scrollLeft + scroll.clientWidth - margen) {
      scroll.scrollLeft = cursorX - scroll.clientWidth + margen;
    } else if (cursorX < scroll.scrollLeft + margen) {
      scroll.scrollLeft = Math.max(0, cursorX - margen);
    }
  }, [valor, cursorIdx]);

  const focoInput = () => inputRef.current?.focus({ preventScroll: true });

  // Click en la ventana enfoca el input (salvo que se esté seleccionando texto).
  const onClickTerminal = () => {
    const sel = window.getSelection();
    if (sel && !sel.isCollapsed) return;
    focoInput();
  };

  const online = salud?.estado === "ok";

  return (
    <div className="vista vista-terminal">
      <div className="fila term-cabecera">
        <h1 className="vista-titulo">Terminal</h1>
        <div className="term-cab-acciones">
          <button
            type="button"
            className="icon-btn"
            title="Limpiar pantalla (estado conservado)"
            aria-label="Limpiar pantalla"
            onClick={() => setLineas([])}
          >
            <Eraser size={15} />
          </button>
          <button
            type="button"
            className="icon-btn"
            title="Ayuda de comandos"
            aria-label="Ayuda de comandos"
            onClick={() => ejecutar("ayuda")}
          >
            <CircleHelp size={16} />
          </button>
        </div>
      </div>
      <p className="vista-sub">
        Simulación del REPL <code>sbc</code>: mismo motor, mismos comandos — la sesión
        vive acá y consulta la API. <code>ayuda</code> lista los comandos.
      </p>

      <div className="term" onClick={onClickTerminal}>
        {/* barra de título estilo ventana */}
        <div className="term-top">
          <span className="term-dot r" />
          <span className="term-dot a" />
          <span className="term-dot v" />
          <span className="term-top-titulo">
            <TerminalSquare size={13} /> sbc — repl
          </span>
          <span className={`term-top-estado ${online ? "on" : "off"}`}>
            {online
              ? `${salud?.motor ?? "motor"} v${salud?.version ?? "?"} · ${salud?.reglas ?? "?"} reglas`
              : "motor sin conexión"}
          </span>
        </div>

        {/* scrollback + línea de edición */}
        <div className="term-scroll" ref={scrollRef} onScroll={onScroll}>
          <div className="term-contenido">
            {lineas.map((linea) => (
              <div key={linea.id} className="term-linea">
                {linea.segs.map((s, i) => (
                  <span key={i} className={s.c ? `t-${s.c}` : undefined}>
                    {s.t}
                  </span>
                ))}
              </div>
            ))}

            {ocupado && <div className="term-linea term-pendiente">… consultando al motor</div>}

            {/* línea de edición: input real transparente sobre el espejo
                (espejo = lo que se ve: prompt + texto + cursor bloque) */}
            <div className="term-linea term-linea-input">
              <span className="t-prompt">{PROMPT}</span>
              <span className="term-espejo">
                {valor.slice(0, cursorIdx)}
                <span className="term-cursor" aria-hidden>
                  {cursorIdx < valor.length ? valor[cursorIdx] : " "}
                </span>
                {valor.slice(cursorIdx + (cursorIdx < valor.length ? 1 : 0))}
              </span>
              {/* sonda de ancho de caracter (misma fuente) para el scroll-x al cursor */}
              <span ref={probeRef} className="term-probe" aria-hidden>
                0
              </span>
              <input
                ref={inputRef}
                className="term-real"
                value={valor}
                onChange={(e) => {
                  setValor(e.target.value);
                  syncCursor(e.target);
                  histIdxRef.current = -1;
                }}
                onKeyDown={onKeyDown}
                onSelect={(e) => syncCursor(e.currentTarget)}
                onFocus={(e) => syncCursor(e.target)}
                autoFocus
                autoComplete="off"
                autoCapitalize="off"
                autoCorrect="off"
                spellCheck={false}
                aria-label="Entrada de la terminal sbc"
              />
            </div>
          </div>
        </div>

        {!listo && <div className="term-pie">cargando diccionario y catálogo…</div>}
      </div>
    </div>
  );
}

/** Línea de echo: prompt + comando tecleado. */
function ln2seg(cmd: string): Linea {
  return [
    { t: PROMPT, c: "prompt" },
    { t: cmd, c: "cmd" },
  ];
}
