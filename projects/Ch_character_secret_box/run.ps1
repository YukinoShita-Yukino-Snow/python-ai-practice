param([int]$Port = 8000, [switch]$Reload)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pythonPath = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { $pythonPath = 'python' }
$serverArgs = @('-m', 'uvicorn', 'main:app', '--app-dir', $PSScriptRoot, '--host', '127.0.0.1', '--port', "$Port")
if ($Reload) { $serverArgs += @('--reload', '--reload-dir', $PSScriptRoot) }
& $pythonPath @serverArgs
exit $LASTEXITCODE
