$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot ".agent-pids.json"

if (Test-Path -LiteralPath $PidFile) {
    $pids = Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json
    foreach ($processId in @($pids.BackendPid, $pids.FrontendPid)) {
        if ($processId) {
            Stop-Process -Id ([int]$processId) -Force
        }
    }
    Remove-Item -LiteralPath $PidFile -Force
}

Write-Host "AI Video Agent stopped."
