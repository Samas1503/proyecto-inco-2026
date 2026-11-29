# packaging/ — instaladores del programa local del SBC

Instaladores/paquetes de `sbc-inventarios`, el binario autocontenido
(PyInstaller onefile) que compila `../compilar-ejecutable.sh` (Linux) o
`../compilar-ejecutable.ps1` (Windows). Todos instalan lo mismo: el
binario en `/opt/sbc-inventarios/`, un lanzador en PATH, entrada de menú
`.desktop` e ícono (en Windows es solo un zip portable, sin instalador).

## Instaladores disponibles

| Paquete | Plataforma | Cómo instalar | Dónde se genera |
|---|---|---|---|
| `sbc-inventarios-linux-x86_64.tar.gz` | Linux genérico x86_64 | `tar xzf … && cd sbc-inventarios-linux-x86_64 && ./sbc-inventarios` | `../compilar-ejecutable.sh` (local o CI) |
| `sbc-inventarios_<ver>_amd64.deb` | Debian, Ubuntu y derivadas | `sudo dpkg -i sbc-inventarios_<ver>_amd64.deb` → comando `sbc-inventarios` y entrada en el menú | `debian/construir-deb.sh` (local o CI) |
| `sbc-inventarios-<ver>-<rel>-x86_64.pkg.tar.zst` | Arch y derivadas | `sudo pacman -U sbc-inventarios-*.pkg.tar.zst`, o `makepkg -si` desde `arch/` | `arch/PKGBUILD` con `makepkg` (o CI) |
| `sbc-inventarios-windows-x86_64.zip` | Windows 10/11 x86_64 | descomprimir y doble clic en `sbc-inventarios.exe` | `../compilar-ejecutable.ps1` (solo CI) |

Desinstalación: `sudo dpkg -r sbc-inventarios` / `sudo pacman -R
sbc-inventarios` / borrar la carpeta del zip o tarball.

## Cómo se regenera cada uno

### Local (esta máquina, Linux)

```bash
cd frontend
./compilar-ejecutable.sh                        # binario + tarball
./packaging/debian/construir-deb.sh 1.1.0       # .deb (necesita dpkg-deb)
cd packaging/arch && makepkg -si                # .pkg.tar.zst (solo en Arch)
```

- `construir-deb.sh` es idempotente, se autolocaliza y toma el binario ya
  compilado de `frontend/binario/` (falla con mensaje claro si no existe).
- El `PKGBUILD` apunta al tarball publicado en el GitHub Release v1.1.0;
  `makepkg` lo descarga y verifica con `sha256sums`. Para un release
  nuevo hay que actualizar `pkgver` y el hash (`makepkg -g` lo calcula).
- En un Linux sin `makepkg` se puede construir el `.pkg.tar.zst` igual
  con Docker (es lo que hace el CI):
  `docker run --rm -v "$PWD:/build" -w /build archlinux:latest bash -c
  'pacman -Sy --noconfirm base-devel && useradd -m b && chown -R b:b /build
  && su b -c "cd /build && makepkg -s --noconfirm"'`
  (dejando antes en el directorio el tarball con el nombre que espera
  `source=` del PKGBUILD para que no lo descargue).

### CI (GitHub Actions)

`.github/workflows/ejecutables.yml` corre los 4 builds por plataforma:

- **push de un tag `v*`** → compila todo y publica/actualiza el Release
  con los 4 assets (versión de los paquetes = tag sin la `v`).
- **manual (workflow_dispatch)** → mismos builds; si se pasa el input
  `tag_release` adjunta los assets a ese Release existente (p. ej. para
  completar el zip de Windows en un release creado a mano); si no, deja
  los artefactos como artifacts del run.

Los jobs `linux` (tarball + .deb en ubuntu-latest), `arch` (.pkg.tar.zst
en contenedor `archlinux` dentro de ubuntu-latest) y `windows` (zip en
windows-latest) son independientes; `release` los espera a todos.

## Limitaciones honestas

- **Windows sin probar en Windows real.** El `.exe` se compila en CI con
  el mismo `servir.py` multiplataforma (probado en Linux: PR_SET_PDEATHSIG
  queda no-op fuera de Linux, config de usuario en `%APPDATA%`), pero el
  binario final no se ejecutó en un Windows real todavía. Primer candidato
  a sorpresa: SmartScreen/antivirus marcando el ejecutable PyInstaller sin
  firma (falso positivo conocido, el LEEME del zip lo advierte).
- **glibc**: el binario Linux requiere glibc ≥ a la del sistema que lo
  compiló (Ubuntu 24.04 → glibc 2.39; en CI, ubuntu-latest). En Debian
  bookworm (glibc 2.36) o distros más viejas el binario NO arranca
  (`GLIBC_2.XX not found`). Workaround: correr `servir.py` con Python
  instalado, que no tiene esa limitación.
- **Arquitectura**: solo x86_64. ARM (Raspberry Pi, Apple Silicon vía
  VMs, etc.) queda fuera por ahora.
- **El `.deb` no tiene Depends**: es deliberado (binario autocontenido),
  pero significa que `dpkg` no valida nada — un `dpkg -i` en un sistema
  incompatible "instala bien" y falla al ejecutar.
- **Sin auto-update**: cada versión nueva hay que descargarla/instalarla
  a mano.
- **El CI no se corrió todavía**: el workflow está validado con
  actionlint pero pendiente de la primera corrida real al pushear un tag.

## Estructura

```
packaging/
├── README.md                    este archivo
├── debian/
│   ├── construir-deb.sh         build idempotente del .deb
│   ├── DEBIAN/{control,postinst}
│   └── usr/…                    árbol del paquete (lanzador, .desktop)
└── arch/
    ├── PKGBUILD                 makepkg -si (source = tarball del release)
    ├── sbc-inventarios.launcher
    ├── sbc-inventarios.desktop
    └── sbc-inventarios.svg      copia de ../../icono.svg
```
