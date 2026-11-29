// Config en runtime de la URL del backend para esta copia local.
// ACTIVO: API local (mientras no exista el deploy en Vercel):
window.__SBC_API_URL__ = "http://localhost:8000";
// POST-DEPLOY: comentar la línea de arriba y usar la URL real de Vercel:
// window.__SBC_API_URL__ = "https://sbc-backend.vercel.app";
