# Descarga un modelo del CDN y lo somete a tract-probe con timeout.
# Uso: powershell -File spec\probe_model.ps1 -Key /models/isnet_quint8 -TimeoutSec 180
param(
  [Parameter(Mandatory = $true)][string]$Key,
  [int]$TimeoutSec = 180
)
$ErrorActionPreference = "Stop"
$out = Join-Path $env:TEMP ($Key.Replace('/models/', '').Replace('/', '_') + '.onnx')
if (-not (Test-Path $out) -or (Get-Item $out).Length -eq 0) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\fetch_model.ps1" -Key $Key -Out $out
}
if (-not (Test-Path $out)) { throw "no se pudo descargar $Key"; exit 1 }

$probe = "C:\Users\Formacion SENA\AppData\Local\Temp\tract-probe\target\release\tract-probe.exe"
$inicio = Get-Date
$p = Start-Process $probe -ArgumentList "`"$out`"" -PassThru -NoNewWindow -RedirectStandardOutput "$out.log" -RedirectStandardError "$out.err"
$done = $p.WaitForExit($TimeoutSec * 1000)
$wall = [math]::Round(((Get-Date) - $inicio).TotalSeconds, 1)
if (-not $done) {
  "TIMEOUT tras $wall s (limite $TimeoutSec s) -> tract NO viable para $Key"
  $p.Kill()
} else {
  "termino exit=$($p.ExitCode) tras $wall s de reloj, CPU=$([math]::Round($p.CPU,1)) s"
}
"--- stdout ---"
if (Test-Path "$out.log") { Get-Content "$out.log" }
"--- stderr ---"
if (Test-Path "$out.err") { Get-Content "$out.err" | Select-Object -First 20 }
