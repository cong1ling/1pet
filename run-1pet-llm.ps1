. "$PSScriptRoot\1pet-llm.local.ps1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "src"

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Python venv not found: $python"
}

& $python -m onepet @args
