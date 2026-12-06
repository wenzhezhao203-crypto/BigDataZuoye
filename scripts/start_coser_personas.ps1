param([string] $Root = "D:\SFT")

$ErrorActionPreference = "Stop"
$env:COSER_SFT_ROOT = $Root
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
& (Join-Path $Root ".venv\Scripts\python.exe") -m uvicorn serve_coser_personas:app --app-dir $PSScriptRoot --host 127.0.0.1 --port 8000
exit $LASTEXITCODE
