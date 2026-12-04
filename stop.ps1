# Stop the admin web and the Telegram bot (and optionally the local MariaDB).
# Usage: .\stop.ps1          stop web + bot, keep the database
#        .\stop.ps1 -All     also stop the local MariaDB server
param([switch]$All)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$py = Join-Path $root 'venv\Scripts\python.exe'
$argv = @((Join-Path $root 'tools\launch.py'), 'stop')
if ($All) { $argv += '--all' }
& $py @argv

if ($All) {
    Start-Sleep -Seconds 2
    $still = Get-NetTCPConnection -LocalPort ([int]((Get-Content (Join-Path $root '.env') -Encoding UTF8 |
        Where-Object { $_ -match '^\s*MYSQL_PORT\s*=' } | Select-Object -First 1) -split '=', 2)[1].Trim()) `
        -State Listen -ErrorAction SilentlyContinue
    if ($still) {
        Write-Host "  MariaDB still listening, forcing pid $($still[0].OwningProcess)"
        Stop-Process -Id $still[0].OwningProcess -Force -ErrorAction SilentlyContinue
    }
}
