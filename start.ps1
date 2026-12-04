# Start the project: local MariaDB -> admin web -> Telegram bot.
# Usage:  .\start.ps1            start everything
#         .\start.ps1 -Web       admin web only
#         .\start.ps1 -Bot       Telegram bot only
#         .\start.ps1 -Status    report what is running
#
# Process launching is delegated to tools\launch.py (detached child processes);
# PowerShell's Start-Process is unreliable in non-interactive hosts and the child
# dies with the terminal, so it is not used here.
param(
    [switch]$Web,
    [switch]$Bot,
    [switch]$Status
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# 子进程统一 UTF-8，否则 Windows 默认按 GBK 写 stderr，后台日志页读出来是乱码。
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$env:PYTHONUNBUFFERED = '1'

$py = Join-Path $root 'venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    throw "venv python not found: $py`n  fix: python -m venv venv; .\venv\Scripts\pip install -r requirements.txt"
}

function Read-EnvValue([string]$key, [string]$fallback) {
    $line = Get-Content (Join-Path $root '.env') -Encoding UTF8 |
        Where-Object { $_ -match "^\s*$key\s*=" } | Select-Object -First 1
    if (-not $line) { return $fallback }
    return ($line -split '=', 2)[1].Trim()
}

$dbPort = [int](Read-EnvValue 'MYSQL_PORT' '3307')
$webHost = Read-EnvValue 'ADMIN_WEB_HOST' '127.0.0.1'
$webPort = [int](Read-EnvValue 'ADMIN_WEB_PORT' '8899')
$baseUrl = "http://${webHost}:${webPort}"

function Test-Port([int]$p) {
    return [bool](Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue)
}

if ($Status) {
    & $py (Join-Path $root 'tools\launch.py') status
    if (Test-Port $webPort) { Write-Host "  admin backend: $baseUrl" }
    exit 0
}

# 1) Database (portable MariaDB in .localdb, no admin rights needed) ----------
if (-not (Test-Port $dbPort)) {
    Write-Host "[1/3] starting local MariaDB on port $dbPort ..."
    & $py (Join-Path $root 'tools\bootstrap_localdb.py')
    if ($LASTEXITCODE -ne 0) { throw "database bootstrap failed (exit $LASTEXITCODE)" }
} else {
    Write-Host "[1/3] MariaDB already listening on port $dbPort"
}

# 2) Admin web ---------------------------------------------------------------
if (-not $Bot) {
    Write-Host "[2/3] starting admin web ..."
    & $py (Join-Path $root 'tools\launch.py') web
} else {
    Write-Host "[2/3] admin web skipped (-Bot)"
}

# 3) Telegram bot ------------------------------------------------------------
if (-not $Web) {
    Write-Host "[3/3] starting telegram bot ..."
    & $py (Join-Path $root 'tools\launch.py') bot
} else {
    Write-Host "[3/3] telegram bot skipped (-Web)"
}

Write-Host ''
& $py (Join-Path $root 'tools\launch.py') status
Write-Host ''
Write-Host "admin backend : $baseUrl   (password: ADMIN_WEB_PASSWORD in .env)"
Write-Host "template lib  : $baseUrl/template-library"
Write-Host "live bot log  : logs\bot.log   (also on $baseUrl/logs)"
Write-Host "health check  : .\venv\Scripts\python.exe tools\healthcheck.py"
Write-Host "auth probe    : .\venv\Scripts\python.exe tools\probe_admin_auth.py"
Write-Host "stop          : .\stop.ps1        (add -All to also stop MariaDB)"
