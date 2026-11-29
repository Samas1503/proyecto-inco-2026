/**
 * Cliente HTTP de la API del motor SBC.
 *
 * Base URL: variable `VITE_API_URL`, default "/api". En dev, vite proxifica
 * "/api" -> http://localhost:8000 (ver vite.config.ts); en deploy separado,
 * VITE_API_URL apunta al backend publicado (p. ej. https://sbc-api...).
 *
 * `VITE_USE_MOCKS=true` sirve respuestas de src/mocks.ts sin tocar la red —
 * útil para trabajar el diseño sin backend. Default: API real.
 */

import type {
  Estadisticas,
  FeedbackRequest,
  FeedbackResponse,
  Historial,
  Proposiciones,
  ReglaCreada,
  ReglaInfo,
  ReglaNueva,
  ReglasCustom,
  ResultadoConsulta,
  Salud,
  ValidacionRegla,
} from "./types";
import { mocks } from "./mocks";

const runtimeUrl = (typeof window !== "undefined" && (window as unknown as { __SBC_API_URL__?: string }).__SBC_API_URL__) || "";
const BASE_URL = (runtimeUrl || ((import.meta.env.VITE_API_URL as string | undefined) ?? "/api")).replace(/\/+$/, "");
const USE_MOCKS = ["true", "1", "yes"].includes(
  String(import.meta.env.VITE_USE_MOCKS ?? "").toLowerCase()
);

export const API_BASE = BASE_URL;
export const MODO_MOCK = USE_MOCKS;

export class ApiError extends Error {
  status: number;
  constructor(status: number, mensaje: string) {
    super(mensaje);
    this.status = status;
  }
}

async function request<T>(ruta: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${BASE_URL}${ruta}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    throw new ApiError(
      0,
      "No se pudo conectar con el motor. ¿Está corriendo la API? (uvicorn motor_sbc.api:app --port 8000)"
    );
  }
  if (!resp.ok) {
    let detalle = `${resp.status} ${resp.statusText}`;
    try {
      const cuerpo = await resp.json();
      if (cuerpo?.detail) detalle = typeof cuerpo.detail === "string" ? cuerpo.detail : JSON.stringify(cuerpo.detail);
    } catch {
      /* cuerpo no JSON */
    }
    throw new ApiError(resp.status, detalle);
  }
  return resp.json() as Promise<T>;
}

function mock<T>(fn: () => T, ms = 450): Promise<T> {
  return new Promise((resolve, reject) =>
    setTimeout(() => {
      try {
        resolve(fn());
      } catch (e) {
        // los mocks pueden lanzar ApiError para simular 422/404 del contrato
        reject(e);
      }
    }, ms)
  );
}

export const api = {
  salud(): Promise<Salud> {
    return USE_MOCKS ? mock(mocks.salud, 200) : request<Salud>("/salud");
  },

  consultarTexto(texto: string): Promise<ResultadoConsulta> {
    return USE_MOCKS
      ? mock(() => mocks.consultarTexto(texto), 700)
      : request<ResultadoConsulta>("/consultar", {
          method: "POST",
          body: JSON.stringify({ texto }),
        });
  },

  consultarHechos(hechos: string[]): Promise<ResultadoConsulta> {
    return USE_MOCKS
      ? mock(() => mocks.consultarHechos(hechos), 700)
      : request<ResultadoConsulta>("/consultar", {
          method: "POST",
          body: JSON.stringify({ hechos }),
        });
  },

  consultarCaso(numero: number): Promise<ResultadoConsulta> {
    return USE_MOCKS
      ? mock(() => mocks.consultarCaso(numero), 700)
      : request<ResultadoConsulta>(`/caso/${numero}`, { method: "POST" });
  },

  historial(limite = 20): Promise<Historial> {
    return USE_MOCKS ? mock(mocks.historial, 300) : request<Historial>(`/historial?limite=${limite}`);
  },

  estadisticas(): Promise<Estadisticas> {
    return USE_MOCKS ? mock(mocks.estadisticas, 300) : request<Estadisticas>("/estadisticas");
  },

  feedback(payload: FeedbackRequest): Promise<FeedbackResponse> {
    return USE_MOCKS
      ? mock(() => mocks.feedback(payload), 400)
      : request<FeedbackResponse>("/feedback", {
          method: "POST",
          body: JSON.stringify(payload),
        });
  },

  reglas(): Promise<ReglaInfo[]> {
    return USE_MOCKS ? mock(mocks.reglas, 250) : request<ReglaInfo[]>("/reglas");
  },

  proposiciones(): Promise<Proposiciones> {
    return USE_MOCKS ? mock(mocks.proposiciones, 250) : request<Proposiciones>("/proposiciones");
  },

  validarRegla(payload: ReglaNueva): Promise<ValidacionRegla> {
    return USE_MOCKS
      ? mock(() => mocks.validarRegla(payload), 550)
      : request<ValidacionRegla>("/reglas/validar", {
          method: "POST",
          body: JSON.stringify(payload),
        });
  },

  reglasCustom(): Promise<ReglasCustom> {
    return USE_MOCKS ? mock(mocks.reglasCustom, 250) : request<ReglasCustom>("/reglas/custom");
  },

  crearRegla(payload: ReglaNueva): Promise<ReglaCreada> {
    return USE_MOCKS
      ? mock(() => mocks.crearRegla(payload), 500)
      : request<ReglaCreada>("/reglas", {
          method: "POST",
          body: JSON.stringify(payload),
        });
  },

  eliminarReglaCustom(id: number): Promise<{ estado: string }> {
    return USE_MOCKS
      ? mock(() => mocks.eliminarReglaCustom(id), 350)
      : request<{ estado: string }>(`/reglas/custom/${id}`, { method: "DELETE" });
  },
};
