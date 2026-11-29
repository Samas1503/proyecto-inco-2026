/**
 * Vista principal: chat con el agente SBC + panel derecho de stats.
 * - El usuario escribe la situación del día en lenguaje natural.
 * - El agente responde con interpretación + decisiones + preguntas sugeridas.
 * - Las preguntas sugeridas re-consultan agregando el hecho faltante.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { SendHorizonal, User } from "lucide-react";
import { api } from "../api";
import type {
  Mensaje,
  PreguntaSugerida,
  Proposiciones,
  ResultadoConsulta,
  Salud,
} from "../types";
import { fmtHora } from "../domain";
import AgentBubble from "./AgentBubble";
import PanelDerecho from "./PanelDerecho";

const SUGERENCIAS = [
  "Hace frío y vienen familias",
  "Es quincena y hace sol",
  "Es domingo por la tarde, hay quiebre de stock y las carnicerías están cerradas",
  "Hay partido Boca River",
];

interface Props {
  salud: Salud | null;
  onConsulta: (consultaId?: number) => void; // refresca stats + precarga feedback
  consultaInicial?: string; // deep-link ?q=...
  panelOculto: boolean; // colapso del panel derecho (estado del shell)
  panelAbierto: boolean; // apertura como drawer overlay en mobile
  onOcultarPanel: () => void;
  onCerrarPanel: () => void; // cierre del drawer mobile (X / backdrop / Esc)
}

let secuencia = 0;
const nuevoId = () => `m${Date.now()}_${secuencia++}`;

export default function ChatView({ salud, onConsulta, consultaInicial, panelOculto, panelAbierto, onOcultarPanel, onCerrarPanel }: Props) {
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [texto, setTexto] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [props_, setProps] = useState<Proposiciones>({});
  const [refreshKey, setRefreshKey] = useState(0);
  const finRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const online = salud?.estado === "ok";

  useEffect(() => {
    api.proposiciones().then(setProps).catch(() => {});
  }, []);

  /* Auto-scroll al último mensaje. Se usa un centinela + scrollIntoView:
     en desktop el contenedor scrolleable es .mensajes, pero en <=1024px el
     layout pasa a columna y quien scrollea es .chat-layout — scrollIntoView
     sube por los ancestros hasta el que corresponda en cada caso. */
  useEffect(() => {
    finRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [mensajes]);

  const agregarResultado = useCallback(
    (promesa: Promise<ResultadoConsulta>) => {
      const idAgente = nuevoId();
      setMensajes((ms) => [...ms, { rol: "agente", id: idAgente, ts: Date.now() / 1000, cargando: true }]);
      setOcupado(true);
      promesa
        .then((resultado) => {
          setMensajes((ms) =>
            ms.map((m) => (m.id === idAgente ? { ...m, cargando: false, resultado } : m))
          );
          setRefreshKey((k) => k + 1);
          onConsulta(resultado.consulta_id);
        })
        .catch((e: Error) => {
          setMensajes((ms) =>
            ms.map((m) => (m.id === idAgente ? { ...m, cargando: false, error: e.message } : m))
          );
        })
        .finally(() => {
          setOcupado(false);
          inputRef.current?.focus();
        });
    },
    [onConsulta]
  );

  const enviar = useCallback(
    (t: string) => {
      const limpio = t.trim();
      if (!limpio || ocupado) return;
      setMensajes((ms) => [...ms, { rol: "usuario", id: nuevoId(), texto: limpio, ts: Date.now() / 1000 }]);
      setTexto("");
      agregarResultado(api.consultarTexto(limpio));
    },
    [ocupado, agregarResultado]
  );

  const confirmar = useCallback(
    (p: PreguntaSugerida, iniciales: string[]) => {
      if (ocupado) return;
      setMensajes((ms) => [
        ...ms,
        {
          rol: "usuario",
          id: nuevoId(),
          texto: `Confirmo: ${p.descripcion_faltante} (${p.faltante})`,
          ts: Date.now() / 1000,
        },
      ]);
      agregarResultado(api.consultarHechos([...iniciales, p.faltante]));
    },
    [ocupado, agregarResultado]
  );

  const correrCaso = useCallback(
    (n: number) => {
      if (ocupado) return;
      setMensajes((ms) => [...ms, { rol: "usuario", id: nuevoId(), texto: `Ejecutar caso formal ${n}`, ts: Date.now() / 1000 }]);
      agregarResultado(api.consultarCaso(n));
    },
    [ocupado, agregarResultado]
  );

  // Deep-link ?q=...: dispara una única consulta inicial al montar.
  const inicialDisparada = useRef(false);
  useEffect(() => {
    if (consultaInicial && !inicialDisparada.current) {
      inicialDisparada.current = true;
      enviar(consultaInicial);
    }
  }, [consultaInicial, enviar]);

  return (
    <div className="chat-layout">
      <div className="chat-col">
        <header className="chat-header">
          <div className="agente-avatar">🍽️</div>
          <div>
            <div className="agente-nombre">Agente SBC</div>
            <div className={`agente-estado ${online ? "on" : "off"}`}>
              <span className={`punto ${online ? "on" : "off"}`} />
              {online ? "En línea" : "Sin conexión"} · Motor de inferencia
            </div>
          </div>
          <div className="chat-header-extra">
            {[1, 2, 3].map((n) => (
              <button key={n} className="boton-sec" onClick={() => correrCaso(n)} disabled={ocupado}>
                Caso {n}
              </button>
            ))}
          </div>
        </header>

        <div className="mensajes">
          {mensajes.length === 0 && (
            <div className="chat-vacio">
              <div className="vacio-avatar">🍽️</div>
              <h2>Contame cómo viene el día</h2>
              <p>
                Describí la situación del restaurante en lenguaje natural — clima, clientes,
                eventos, stock — y el motor de 30 reglas razona sobre las decisiones de
                compra, menú y operación.
              </p>
              <div className="sugerencias">
                {SUGERENCIAS.map((s) => (
                  <button key={s} className="sugerencia" onClick={() => enviar(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {mensajes.map((m) =>
            m.rol === "usuario" ? (
              <div key={m.id} className="msg usuario">
                <div className="msg-avatar usuario"><User size={15} /></div>
                <div className="msg-cuerpo">
                  <div className="burbuja">{m.texto}</div>
                  <div className="msg-hora">{fmtHora(m.ts)}</div>
                </div>
              </div>
            ) : (
              <div key={m.id} className="msg agente">
                <div className="msg-avatar agente">🍽️</div>
                <div className="msg-cuerpo-agente">
                  <AgentBubble msg={m} props_={props_} onConfirmar={confirmar} ocupado={ocupado} />
                </div>
              </div>
            )
          )}
          {/* centinela del auto-scroll */}
          <div ref={finRef} />
        </div>

        <div className="chat-input">
          <form
            className="input-caja"
            onSubmit={(e) => {
              e.preventDefault();
              enviar(texto);
            }}
          >
            <input
              ref={inputRef}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              placeholder="Describí la situación del día… (p. ej. “hace frío y vienen familias”)"
              disabled={ocupado}
            />
            <button type="submit" className="boton-send" disabled={ocupado || !texto.trim()} aria-label="Enviar">
              <SendHorizonal size={17} />
            </button>
          </form>
          <div className="input-ayuda">
            Encadenamiento hacia adelante sobre Experta · la interpretación de frases es determinista
            (coincidencia del dominio, no un modelo de lenguaje).
          </div>
        </div>
      </div>

      <PanelDerecho
        salud={salud}
        refreshKey={refreshKey}
        oculto={panelOculto}
        abierto={panelAbierto}
        onOcultar={onOcultarPanel}
        onCerrar={onCerrarPanel}
      />
    </div>
  );
}
