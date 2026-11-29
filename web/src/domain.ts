/**
 * Conocimiento estático del dominio SBC que el frontend necesita sin consultar
 * la API: rango de reglas por módulo, categorías de proposiciones y helpers de
 * presentación (colores, formato).
 */

export type Modulo = "A" | "B" | "C" | "D" | "E";

export const MODULOS: Record<
  Modulo,
  { nombre: string; rango: [number, number]; color: string }
> = {
  A: { nombre: "Demanda y menú", rango: [1, 11], color: "#8B5CF6" },
  B: { nombre: "Compras y prioridades", rango: [12, 18], color: "#60A5FA" },
  C: { nombre: "Almacenamiento", rango: [19, 25], color: "#2DD4BF" },
  D: { nombre: "Crisis operativas", rango: [26, 27], color: "#F43F5E" },
  E: { nombre: "Mermas y precios", rango: [28, 30], color: "#FBBF24" },
};

export function moduloDeRegla(numero: number): Modulo {
  for (const [mod, info] of Object.entries(MODULOS) as [Modulo, (typeof MODULOS)[Modulo]][]) {
    if (numero >= info.rango[0] && numero <= info.rango[1]) return mod;
  }
  return "A";
}

export const MODULO_ORDEN: Modulo[] = ["A", "B", "C", "D", "E"];

/** Categorías del diccionario de proposiciones A..BN (marcos.py). */
export const CATEGORIA_COLOR: Record<string, string> = {
  Contexto: "#60A5FA",
  Cliente: "#8B5CF6",
  Insumo: "#2DD4BF",
  Proveedor: "#FBBF24",
  Operacion: "#FB923C",
  Accion: "#34D399",
};

export function categoriaColor(categoria: string | undefined): string {
  return (categoria && CATEGORIA_COLOR[categoria]) || "#8B93A7";
}

/** Letra formal de una regla (tabla R_A..R_AD): 1->A, 26->Z, 27->AA, 30->AD. */
export function letraRegla(n: number): string {
  let letras = "";
  let x = n;
  while (x > 0) {
    const resto = (x - 1) % 26;
    x = Math.floor((x - 1) / 26);
    letras = String.fromCharCode(65 + resto) + letras;
  }
  return letras;
}

export function etiquetaRegla(n: number): string {
  return `R_${letraRegla(n)} / R${n}`;
}

/** Fecha corta en español para el historial. */
export function fmtFecha(ts: number): string {
  const d = new Date(ts * 1000);
  return d.toLocaleDateString("es-AR", { day: "2-digit", month: "short" });
}

export function fmtHora(ts: number): string {
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString("es-AR", { hour: "2-digit", minute: "2-digit" });
}

export function fmtFechaHora(ts: number): string {
  return `${fmtFecha(ts)} · ${fmtHora(ts)}`;
}

/** Porcentaje legible de una certeza 0..1 (Laplace). */
export function fmtCerteza(c: number | null | undefined): string {
  if (c === null || c === undefined) return "—";
  return `${Math.round(c * 100)}%`;
}
