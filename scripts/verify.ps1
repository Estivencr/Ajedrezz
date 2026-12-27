# Puerta de calidad única: lo que corre el agente y el CI. Debe pasar antes de dar algo por terminado.
$venvScripts = Join-Path (Split-Path -Parent $PSScriptRoot) ".venv\Scripts"
if ((Test-Path $venvScripts) -and ($env:PATH -notlike "*$venvScripts*")) {
    $env:PATH = "$venvScripts;$env:PATH"  # no hace falta activar el venv a mano
}
$steps = @(
    @("ruff", "check", "src", "tests"),
    @("ruff", "format", "--check", "src", "tests"),
    @("mypy"),
    @("lint-imports"),
    @("pytest", "-q")
)
foreach ($s in $steps) {
    Write-Host "==> $($s -join ' ')" -ForegroundColor Cyan
    $cmd = $s[0]
    $cmdArgs = @($s | Select-Object -Skip 1)
    & $cmd @cmdArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "VERIFY FAILED en: $($s -join ' ')" -ForegroundColor Red
        exit 1
    }
}
Write-Host "VERIFY OK" -ForegroundColor Green
