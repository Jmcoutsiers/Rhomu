# Inicia la aplicación de escritorio Rhomu Admin Tool usando el entorno virtual local.
$ErrorActionPreference = "Stop"
$AdminDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $AdminDir ".venv\Scripts\python.exe"
$MainPy = Join-Path $AdminDir "main.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "No se encontró el entorno virtual en $PythonExe. Ejecutá: python -m venv .venv && .venv\Scripts\pip install -r requirements.txt"
}

& $PythonExe $MainPy
