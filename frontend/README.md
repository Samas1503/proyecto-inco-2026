# frontend/ — copia local de la web del SBC (servible con Python)

Contenido: **build exacto de `web/`** (dashboard React) + `servir.py` para
ejecutarlo sin node/npm, solo con Python 3.

## Ejecutar como programa (recomendado)

Con **doble click en `ejecutar.sh`** (el gestor de archivos puede preguntar
"Ejecutar"), o desde terminal:

```bash
./ejecutar.sh                    # abre el navegador en http://localhost:8080
./ejecutar.sh --sin-navegador    # sin abrir navegador (servidores/SSH)
```

El lanzador levanta el servidor, abre el navegador por defecto y muestra una
consola de estado: **cerrar esa ventana o Ctrl+C detiene todo**. Si el puerto
8080 está ocupado usa el siguiente libre, y avisa qué backend está
configurado en `config.js` (y si hay uno local corriendo en `:8000`).

Para que aparezca **en el menú de aplicaciones** del escritorio:

```bash
./instalar-acceso-directo.sh
```

Copia `SBC Inventarios.desktop` (la plantilla que está en esta carpeta) a
`~/.local/share/applications/` con las rutas absolutas ya resueltas (sin
sudo). Si movés el proyecto de lugar, volvé a correrlo. Para desinstalar:
`rm "~/.local/share/applications/SBC Inventarios.desktop"`.

## Uso manual

```bash
python3 frontend/servir.py              # http://localhost:8080
python3 frontend/servir.py --puerto 9000 --sin-navegador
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
# (no pisar servir.py, ejecutar.sh, el .desktop ni este README:
#  dist solo trae index.html, assets/ y config.js)
```

## Camino futuro: ejecutable único

Si alguna vez se quisiera un binario autocontenido (sin pedir `python3` en el
sistema), `servir.py` se puede congelar con PyInstaller
(`pyinstaller --onefile servir.py`). Hoy no hace falta: el lanzador solo usa
stdlib + bash y cualquier Linux con Python 3 lo corre tal cual.

La interfaz Streamlit original quedó como referencia histórica en git
(`git log -- frontend/`); la UI principal del proyecto es la web React.
