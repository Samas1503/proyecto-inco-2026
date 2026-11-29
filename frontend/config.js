// Backend al que consulta esta copia local.
// Por defecto: el deploy de produccion en Vercel.
// Para usar el backend local, comentar la primera linea y descomentar la segunda:
window.__SBC_API_URL__ = "https://sbc-backend-phi.vercel.app";
// window.__SBC_API_URL__ = "http://localhost:8000";
// Marca de edicion: oculta las vistas exclusivas de la edicion web (presentacion).
window.__SBC_EDICION__ = "local";
