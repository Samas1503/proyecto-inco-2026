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

## Ejecutable único (sin Python)

`servir.py` también se compila a un **binario autocontenido** con
PyInstaller: corre en cualquier Linux de la misma arquitectura sin Python
instalado y sin el repo.

```bash
./compilar-ejecutable.sh          # genera binario/sbc-inventarios
                                  # + binario/sbc-inventarios-*.tar.gz
```

El script es idempotente, se autolocaliza e instala PyInstaller en el venv
si falta. El tarball incluye el binario, un `config.js` de ejemplo y un
LEEME de uso: es lo que se adjunta como asset en los GitHub Releases.

Para Windows existe el equivalente `compilar-ejecutable.ps1` (PowerShell;
PyInstaller no cross-compila, así que el `.exe` solo sale de un Windows
real — normalmente el CI, ver `packaging/README.md`).

### Instaladores (.deb, Arch, Windows)

En [`packaging/`](packaging/README.md) está todo lo relativo a
instaladores nativos: el script `packaging/debian/construir-deb.sh`
genera el `.deb` (instala en `/opt` + lanzador `sbc-inventarios` +
entrada de menú), `packaging/arch/PKGBUILD` permite `makepkg -si` en
Arch, y `.github/workflows/ejecutables.yml` produce los 4 assets
(tarball, .deb, .pkg.tar.zst, zip de Windows) al pushear un tag `v*`.

Los estáticos de la web viajan **dentro** del ejecutable. La única
excepción es `config.js`: en el primer arranque el binario lo copia junto
a sí mismo (o a `~/.config/sbc-inventarios/` si esa carpeta no es
escribible) y sirve esa copia — así el usuario puede cambiar de backend
sin recompilar. Los flags son los mismos que en modo script
(`--puerto`, `--sin-navegador`).

## Regenerar la copia tras cambios en web/

Flujo completo para publicar una actualización del frontend (build web →
copia local → ejecutable):

```bash
cd web && npm run build
rm -rf ../frontend/assets && cp -r dist/* ../frontend/
# restaurar el config.js pensado para el usuario final (el de web/public
# detecta el host y no lleva instrucciones):
git checkout -- ../frontend/config.js   # o editarlo a mano
cd ../frontend && ./compilar-ejecutable.sh
```

- `rm -rf assets` antes de copiar evita acumular bundles viejos con hash
  que el `index.html` nuevo ya no referencia.
- `dist/` solo trae `index.html`, `assets/` y `config.js`: no pisa
  `servir.py`, `ejecutar.sh`, el `.desktop` ni este README.
- Recompilar el binario es lo que hace descargable la versión nueva:
  subir el tarball resultante al Release correspondiente.

La interfaz Streamlit original quedó como referencia histórica en git
(`git log -- frontend/`); la UI principal del proyecto es la web React.
