# Build manual de BG Eraser para Windows x64 (sin electron-packager)
# Uso: powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $root "dist\win-x64-unpacked"

# 1. Buscar el ZIP de Electron v30.5.1 x64 en la cache
$zip = Get-ChildItem "$env:LOCALAPPDATA\electron\Cache" -Recurse -Filter "electron-v30.5.1-win32-x64.zip" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $zip) { throw "No se encontro electron-v30.5.1-win32-x64.zip en la cache" }

# 2. Extraer Electron
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
Expand-Archive -Path $zip.FullName -DestinationPath $out -Force

# 3. Renombrar el ejecutable
Rename-Item (Join-Path $out "electron.exe") "BG Eraser.exe"

# 4. Colocar la aplicacion (resources\app) sin node_modules ni datos de sesion
$app = Join-Path $out "resources\app"
New-Item -ItemType Directory -Path $app -Force | Out-Null
Remove-Item -Recurse -Force (Join-Path $out "resources\default_app.asar") -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root "app.py") $app
Copy-Item (Join-Path $root "main.js") $app
Copy-Item (Join-Path $root "preload.js") $app
Copy-Item (Join-Path $root "package.json") $app
Copy-Item (Join-Path $root "templates") (Join-Path $app "templates") -Recurse
Copy-Item (Join-Path $root "USUARIO_GUIA.txt") $app -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root "start_server.bat") $app -ErrorAction SilentlyContinue

Write-Host "OK: $out\BG Eraser.exe"
