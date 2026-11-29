# Compila la versión local del SBC en un ejecutable único para Windows
# (PyInstaller --onefile): corre sin necesidad de Python ni del repo.
#
#   .\compilar-ejecutable.ps1
#
# Es el equivalente Windows de compilar-ejecutable.sh (que es bash/unix y
# no corre acá). Salida en binario/ (gitignoreado, regenerable):
#   - sbc-inventarios.exe                      ejecutable para Windows x86_64
#   - sbc-inventarios-windows-x86_64.zip       paquete de distribución
#     (.exe + config.js de ejemplo + LEEME.md), listo para adjuntar
#     a un GitHub Release.
#
# Usa el venv del proyecto (..\.venv) si existe; si no, crea uno de build
# desechable en binario\.build-venv. Instala PyInstaller ahí si falta.
# Idempotente y se autolocaliza: puede correrse desde cualquier cwd.
#
# OJO: el separador de --add-data en Windows es ";" (en Linux ":").
#
# Requiere PowerShell 5.1+ (viene con Windows) y Python 3.10+ en PATH.

$ErrorActionPreference = "Stop"

$DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition   # frontend\
$RAIZ = Split-Path -Parent $DIR                                 # raíz del repo
$SALIDA = Join-Path $DIR "binario"
$NOMBRE = "sbc-inventarios"
$PYINSTALLER_VERSION = "6.22.3"

# --- intérprete de build -----------------------------------------------------
$VENV = Join-Path $RAIZ ".venv"
$PY = Join-Path $VENV "Scripts\python.exe"
if (-not (Test-Path $PY)) {
    $VENV = Join-Path $SALIDA ".build-venv"
    $PY = Join-Path $VENV "Scripts\python.exe"
    if (-not (Test-Path $PY)) {
        Write-Host "No hay .venv en el repo; creando venv de build en $VENV"
        New-Item -ItemType Directory -Force -Path $SALIDA | Out-Null
        python -m venv $VENV
    }
}

# --- PyInstaller -------------------------------------------------------------
& $PY -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalando PyInstaller $PYINSTALLER_VERSION en $VENV ..."
    & $PY -m pip install --quiet "pyinstaller==$PYINSTALLER_VERSION"
}
Write-Host ("PyInstaller: " + (& $PY -m PyInstaller --version) + "  (venv: $VENV)")

# --- compilación -------------------------------------------------------------
Write-Host "Compilando $NOMBRE (onefile) desde $DIR ..."
& $PY -m PyInstaller `
    --onefile `
    --name $NOMBRE `
    --clean `
    --noconfirm `
    --distpath $SALIDA `
    --workpath (Join-Path $SALIDA "build") `
    --specpath $SALIDA `
    --add-data "$DIR\index.html;." `
    --add-data "$DIR\config.js;." `
    --add-data "$DIR\icono.svg;." `
    --add-data "$DIR\assets;assets" `
    (Join-Path $DIR "servir.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló (exit $LASTEXITCODE)" }

$BIN = Join-Path $SALIDA "$NOMBRE.exe"

# --- paquete de distribución -------------------------------------------------
$PKG = "$NOMBRE-windows-x86_64"
$ZIP = Join-Path $SALIDA "$PKG.zip"
$STAGEDIR = Join-Path $SALIDA $PKG

Remove-Item -Recurse -Force $STAGEDIR -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $STAGEDIR | Out-Null
Copy-Item $BIN (Join-Path $STAGEDIR "$NOMBRE.exe")
Copy-Item (Join-Path $DIR "config.js") (Join-Path $STAGEDIR "config.js")  # copia de ejemplo
$LEEME = @'
# SBC Inventarios - programa local (ejecutable Windows)

Dashboard web del SBC empaquetado como ejecutable unico: **no necesita
Python ni instalar nada**. Solo requiere conexion a internet (la app
consulta el backend configurado en `config.js`; por defecto el deploy de
produccion en Vercel).

## Uso

Doble click en `sbc-inventarios.exe` (o desde una terminal):

    .\sbc-inventarios.exe            # abre http://localhost:8080 en el navegador

La ventana de consola que se abre **es** el servidor: cerrarla o Ctrl+C
lo detiene. Si el puerto 8080 esta ocupado usa el siguiente libre.

Opciones (iguales a las de servir.py):

    .\sbc-inventarios.exe --puerto 9000      # otro puerto preferido
    .\sbc-inventarios.exe --sin-navegador    # no abrir navegador

## Cambiar el backend

En el primer arranque el programa copia `config.js` junto al ejecutable.
Editalo (hay una linea lista para descomentar que apunta a
`http://localhost:8000`) y reinicia el programa. Si la carpeta del
ejecutable no es escribible, la copia se crea en
`%APPDATA%\sbc-inventarios\config.js`.

## Antivirus / SmartScreen

El ejecutable no esta firmado: Windows puede mostrar el aviso azul de
SmartScreen ("Ejecutar de todas formas") y algunos antivirus marcan los
binarios PyInstaller como sospechosos (falso positivo conocido). El
binario se genera desde este repo con GitHub Actions; podes auditar el
workflow en `.github/workflows/ejecutables.yml`.
'@
Set-Content -Path (Join-Path $STAGEDIR "LEEME.md") -Value $LEEME -Encoding UTF8

Remove-Item -Force $ZIP -ErrorAction SilentlyContinue
# El zip contiene la carpeta sbc-inventarios-windows-x86_64/ con los archivos
# dentro (mismo formato que el tarball de Linux).
Compress-Archive -Path $STAGEDIR -DestinationPath $ZIP
Remove-Item -Recurse -Force $STAGEDIR

# --- resumen -------------------------------------------------------------------
Write-Host ""
Write-Host "Listo:"
Get-Item $BIN, $ZIP | ForEach-Object {
    Write-Host ("  {0,8:N1} KB  {1}" -f ($_.Length / 1KB), $_.FullName)
}
Write-Host ""
Write-Host "Probalo con:  $BIN --sin-navegador"
Write-Host "Distribuible: $ZIP"
