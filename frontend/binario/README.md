# binario/ — salida de compilación (no versionada)

Acá caen los artefactos que genera `../compilar-ejecutable.sh`:

- `sbc-inventarios` — ejecutable único (PyInstaller onefile) de la versión
  local: corre sin Python instalado.
- `sbc-inventarios-<plat>-<arch>.tar.gz` — paquete de distribución
  (binario + `config.js` de ejemplo + `LEEME.md`), listo para adjuntar a
  un GitHub Release.
- `build/`, `*.spec`, `.build-venv/` — temporales de PyInstaller.

Todo el contenido es regenerable y está gitignoreado; este README queda
versionado solo para que el directorio exista en el repo.
