/**
 * Edición del build: web vs. copia local.
 *
 * La copia local para ejecutar con Python (`frontend/`) define
 * `window.__SBC_EDICION__ = "local"` en su config.js, que se carga antes
 * que el bundle (igual que `__SBC_API_URL__`). La web desplegada / dev
 * lo deja `undefined`.
 *
 * Hoy solo se usa para excluir la vista "presentacion" de la copia local;
 * mañana puede gatear cualquier feature exclusiva de la edición web.
 *
 * Mismo patrón de acceso que `__SBC_API_URL__` (ver api.ts).
 */
export const ES_EDICION_LOCAL =
  typeof window !== "undefined" &&
  (window as unknown as { __SBC_EDICION__?: string }).__SBC_EDICION__ === "local";
