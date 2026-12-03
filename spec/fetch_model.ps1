# Reensambla un modelo del CDN de staticimgly (los chunks viven en la RAIZ de dist/).
# Uso: powershell -File spec\fetch_model.ps1 -Key /models/isnet_fp16 -Out <ruta>
param(
  [Parameter(Mandatory = $true)][string]$Key,
  [Parameter(Mandatory = $true)][string]$Out
)
$ErrorActionPreference = "Stop"
$base = "https://staticimgly.com/@imgly/background-removal-data/1.7.0/dist/"
$j = (Invoke-WebRequest ($base + "resources.json") -UseBasicParsing -TimeoutSec 60).Content | ConvertFrom-Json
$e = $j.$Key
if ($null -ne $e.size) { "declarado: {0:N0} bytes" -f $e.size }
$dir = Split-Path $Out -Parent
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$fs = [System.IO.File]::Create($Out)
try {
  foreach ($c in $e.chunks) {
    $url = $base + $c.name
    $tmp = Join-Path $env:TEMP ("chunk-" + $c.name)
    Invoke-WebRequest $url -OutFile $tmp -TimeoutSec 300
    $bytes = [System.IO.File]::ReadAllBytes($tmp)
    $want = $c.offsets[1] - $c.offsets[0]
    if ($bytes.Length -ne $want) { throw "tamanio de chunk malo: $($bytes.Length) != $want" }
    $fs.Write($bytes, 0, $bytes.Length)
    Remove-Item $tmp -Force
    "  chunk ok ({0:N0} bytes)" -f $bytes.Length
  }
} finally { $fs.Close() }
$got = (Get-Item $Out).Length
"escrito: {0:N0} bytes" -f $got
if ($null -ne $e.size -and $got -ne $e.size) { throw "TAMANO FINAL NO COINCIDE: $got != $($e.size)" }
"OK modelo completo"
