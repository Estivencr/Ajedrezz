# Crea un acceso directo "Ajedrez" en el escritorio que abre la GUI sin ventana de consola.
# Uso: ./scripts/crear-acceso-directo.ps1 [-Color blancas|negras] [-Nivel 1|2|3]
param(
    [ValidateSet("blancas", "negras")][string]$Color = "blancas",
    [ValidateSet(1, 2, 3)][int]$Nivel = 2
)
$ErrorActionPreference = "Stop"

$raiz = Split-Path -Parent $PSScriptRoot
$pythonw = Join-Path $raiz ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pythonw)) {
    throw "No existe $pythonw. Crea el entorno: python -m venv .venv; pip install -e .[gui]"
}

$ruta = Join-Path ([Environment]::GetFolderPath("Desktop")) "Ajedrez.lnk"
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut($ruta)
$lnk.TargetPath = $pythonw
$lnk.Arguments = "-m ajedrez --gui --color $Color --nivel $Nivel"
$lnk.WorkingDirectory = $raiz
$icono = Join-Path $raiz "assets\ajedrez.ico"
if (Test-Path $icono) { $lnk.IconLocation = $icono }
$lnk.Description = "Ajedrez contra la IA"
$lnk.Save()
Write-Host "Acceso directo creado: $ruta"
