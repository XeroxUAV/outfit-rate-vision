$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$server = Start-Process -FilePath 'uv' -ArgumentList 'run','uvicorn','xerox_style_scan.main:app','--app-dir','src','--host','0.0.0.0','--port','8000' -PassThru -WindowStyle Hidden
try {
    Start-Sleep -Seconds 3
    $edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $edge) { throw 'Microsoft Edge پیدا نشد؛ start-app.ps1 را اجرا کنید و صفحه را دستی باز کنید.' }
    Start-Process $edge -ArgumentList '--kiosk','http://127.0.0.1:8000','--edge-kiosk-type=fullscreen','--no-first-run'
    Write-Host "Kiosk اجرا شد. برای خروج از Edge کلید Alt+F4 و برای توقف سرور stop-app.ps1 را اجرا کنید. PID: $($server.Id)"
} catch { Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue; Write-Error $_; exit 1 }
