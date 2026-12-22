$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try {
    if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
    uv run uvicorn xerox_style_scan.main:app --app-dir src --host 0.0.0.0 --port 8000
} catch {
    Write-Error "اجرای برنامه ناموفق بود: $_"
    exit 1
}
