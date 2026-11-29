// Config en runtime de la URL del backend.
// Vacío = se usa VITE_API_URL del build o "/api" (proxy dev).
// Para la copia local de frontend/: escribir acá la URL del backend en Vercel,
// p. ej.: window.__SBC_API_URL__ = "https://sbc-backend.vercel.app";
window.__SBC_API_URL__ = window.__SBC_API_URL__ || "";
