# Launch pickaxe-edge locally on port 8503 (avoids audience-edge on 8501).
# Usage:  ./start-local.ps1
#
# Runs inside the project-local .venv so this project's deps never collide with
# other projects' (or the global Python's). Create the venv once with:
#   python -m venv .venv
#   .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
#   .venv\Scripts\python.exe -m pip install "streamlit==1.35.0"   # tornado-based; coexists with fastapi
#
# Streamlit Cloud / Render / Fly use their own entry points and ignore this script.

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$venvPy = Join-Path $scriptDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Error "No .venv found. Create it first (see the header of this script)."
}

& $venvPy -m streamlit run ui/app.py `
    --server.port=8503 `
    --server.headless=true `
    --browser.gatherUsageStats=false
