# frontend/ — copia local de la web del SBC (servible con Python)

Contenido: **build exacto de `web/`** (dashboard React) + `servir.py` para
ejecutarlo sin node/npm, solo con Python 3.

## Uso

```bash
python3 frontend/servir.py        # http://localhost:8080
```

## Backend

La URL del backend se lee de `config.js` (editable sin recompilar):

- por defecto apunta al deploy de Vercel (`https://sbc-backend.vercel.app`,
  ajustar al dominio real cuando exista);
- para desarrollo local: `http://localhost:8000` con la API corriendo
  (`uvicorn motor_sbc.api:app`).

## Regenerar la copia tras cambios en web/

```bash
cd web && npm run build && cp -r dist/* ../frontend/
# (no pisar servir.py ni este README: dist solo trae index.html, assets/ y config.js)
```

La interfaz Streamlit original quedó como referencia histórica en git
(`git log -- frontend/`); la UI principal del proyecto es la web React.
