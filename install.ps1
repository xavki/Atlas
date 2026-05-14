# ============================================================
#  ATLAS - Instalador automático (Windows / PowerShell)
#  Uso:  powershell -ExecutionPolicy Bypass -File install.ps1
# ============================================================

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "   INSTALADOR DE ATLAS" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# 1. Comprobar Python
Write-Host "[1/5] Comprobando Python..." -ForegroundColor Yellow
try {
    $pyver = python --version 2>&1
    Write-Host "      $pyver" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python no está instalado o no está en el PATH." -ForegroundColor Red
    Write-Host "Descárgalo de https://www.python.org/downloads/ (marca 'Add to PATH')" -ForegroundColor Red
    exit 1
}

# 2. Crear entorno virtual
Write-Host "[2/5] Creando entorno virtual (.venv)..." -ForegroundColor Yellow
if (-not (Test-Path ".venv")) {
    python -m venv .venv
    Write-Host "      Entorno creado." -ForegroundColor Green
} else {
    Write-Host "      Ya existe, se reutiliza." -ForegroundColor Green
}

$py = ".\.venv\Scripts\python.exe"

# 3. Instalar dependencias
Write-Host "[3/5] Instalando dependencias (puede tardar varios minutos)..." -ForegroundColor Yellow
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements.txt --quiet
Write-Host "      Dependencias instaladas." -ForegroundColor Green

# 4. Chromium para Playwright (opcional)
Write-Host "[4/5] Instalando Chromium para Playwright (navegador)..." -ForegroundColor Yellow
try {
    & $py -m playwright install chromium 2>&1 | Out-Null
    Write-Host "      Chromium instalado." -ForegroundColor Green
} catch {
    Write-Host "      Aviso: Playwright/Chromium no se instaló (browser_control no funcionará)." -ForegroundColor DarkYellow
}

# 5. Crear .env si no existe
Write-Host "[5/5] Configuración..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "      Creado .env desde la plantilla." -ForegroundColor Green
    Write-Host ""
    Write-Host "  >>> IMPORTANTE: edita el archivo .env y pon tu clave de API <<<" -ForegroundColor Magenta
    Write-Host "      (Claude, OpenAI o Gemini - Atlas detecta cuál es sola)" -ForegroundColor Magenta
} else {
    Write-Host "      .env ya existe, no se toca." -ForegroundColor Green
}

if (-not (Test-Path "config\api_keys.json")) {
    Copy-Item "config\api_keys.example.json" "config\api_keys.json"
}

Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "   INSTALACIÓN COMPLETA" -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Siguientes pasos:" -ForegroundColor White
Write-Host "  1. Edita .env y pon tu GEMINI_API_KEY (clave de Claude/OpenAI/Gemini)"
Write-Host "  2. Arranca Atlas:  .\.venv\Scripts\pythonw.exe main.py"
Write-Host "     o haz doble click en Atlas.bat"
Write-Host ""
