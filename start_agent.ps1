$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$BackendPath = Join-Path $ProjectRoot "backend"
$FrontendPath = Join-Path $ProjectRoot "frontend"
$PidFile = Join-Path $ProjectRoot ".agent-pids.json"

if (-not (Test-Path -LiteralPath $PythonPath)) {
    throw "Python virtual environment was not found at $PythonPath"
}

$backend = Start-Process -FilePath $PythonPath `
    -ArgumentList "-m uvicorn api:app --app-dir app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory $BackendPath -WindowStyle Hidden -PassThru

$frontend = Start-Process -FilePath $PythonPath `
    -ArgumentList "-m http.server 5500" `
    -WorkingDirectory $FrontendPath -WindowStyle Hidden -PassThru

@{
    BackendPid = $backend.Id
    FrontendPid = $frontend.Id
} | ConvertTo-Json | Set-Content -LiteralPath $PidFile -Encoding UTF8

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:5500/"
Write-Host "AI Video Agent is running at http://127.0.0.1:5500/"
Write-Host "Backend API: http://127.0.0.1:8000/docs"
