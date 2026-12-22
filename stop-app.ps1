$ErrorActionPreference = 'Continue'
$connections = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $connections) { Write-Host 'برنامه روی پورت 8000 فعال نیست.'; exit 0 }
$ids = $connections | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($id in $ids) {
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id"
    if ($p.CommandLine -match 'uvicorn.*xerox_style_scan') { Stop-Process -Id $id -Force; Write-Host "پردازش برنامه متوقف شد: $id" }
}
