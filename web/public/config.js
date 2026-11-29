// Config en runtime — se carga antes que la app (ver index.html) y tiene
// precedencia sobre la variable de build VITE_API_URL.
// En desarrollo local usa el backend local; en cualquier otro host, el de produccion.
window.__SBC_API_URL__ = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://localhost:8000"
  : "https://sbc-backend-phi.vercel.app";

// Nota: acá NO se define window.__SBC_EDICION__ — queda undefined a propósito.
// La copia local (frontend/config.js) la setea en "local" y eso excluye
// features solo-web como la vista "Presentacion".
