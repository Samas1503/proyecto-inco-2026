// Backend al que consulta esta copia local.
// Por defecto: el deploy de produccion en Vercel (no requiere nada local).
// Para usar el backend local en su lugar, comentar la primera linea y
// descomentar la segunda:
window.__SBC_API_URL__ = "https://sbc-backend-phi.vercel.app";
// window.__SBC_API_URL__ = "http://localhost:8000";

// Edicion de esta copia: la vista "Presentacion" solo existe en la web.
window.__SBC_EDICION__ = "local";
