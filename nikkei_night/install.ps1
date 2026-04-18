#requires -Version 5.1
<#
.SYNOPSIS
    Nikkei Night 自動入力ルーチン インストーラ (Windows)
.DESCRIPTION
    1. pip で依存パッケージをインストール
    2. タスクスケジューラに NikkeiNight タスクを登録 (平日 08:00 JST)
    3. 初回テスト実行
.EXAMPLE
    PS> powershell -ExecutionPolicy Bypass -File .\install.ps1
#>

[CmdletBinding()]
param(
    [string]$InstallDir = "$env:USERPROFILE\Google ドライブ\nikkei_night",
    [switch]$SkipPipInstall,
    [switch]$SkipTestRun
)

$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function Log([string]$msg, [string]$lvl = 'INFO') {
    $ts = Get-Date -Format 'yyyy-MM-ddTHH:mm:ss'
    Write-Host "[$ts] $lvl $msg"
}

# --- 0. 管理者確認 ----------------------------------------------------------
$current = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $current.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Log "管理者権限で再実行してください" 'ERROR'
    exit 1
}

# --- 1. ファイル配置 --------------------------------------------------------
Log "Install dir: $InstallDir"
if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}
Copy-Item -Path (Join-Path $scriptDir 'nikkei_night_v2.py') -Destination $InstallDir -Force
Copy-Item -Path (Join-Path $scriptDir 'requirements.txt')  -Destination $InstallDir -Force
Log "scripts copied"

# --- 2. pip install ---------------------------------------------------------
if (-not $SkipPipInstall) {
    Log "Installing Python packages..."
    $py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if (-not $py) {
        Log "python.exe が PATH にありません。Python 3.10+ を先にインストール: https://www.python.org/downloads/" 'ERROR'
        exit 1
    }
    & $py -m pip install --upgrade pip | Out-Null
    & $py -m pip install -r (Join-Path $InstallDir 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { Log "pip install failed" 'ERROR'; exit 1 }
    Log "pip install ok"
}

# --- 3. タスクスケジューラ登録 ----------------------------------------------
$xmlTemplate = Get-Content (Join-Path $scriptDir 'nikkei_night.xml') -Raw -Encoding UTF8
$xml = $xmlTemplate -replace 'C:\\Users\\dkkoo\\Google ドライブ\\nikkei_night', [Regex]::Escape($InstallDir).Replace('\\', '\')
$xmlPath = Join-Path $env:TEMP 'nikkei_night_task.xml'
[IO.File]::WriteAllText($xmlPath, $xml, [Text.Encoding]::Unicode)

Log "Registering scheduled task 'NikkeiNight'..."
schtasks /Delete /TN "NikkeiNight" /F 2>$null | Out-Null
schtasks /Create /TN "NikkeiNight" /XML $xmlPath /RU $env:USERNAME
if ($LASTEXITCODE -ne 0) { Log "schtasks register failed" 'ERROR'; exit 1 }
Log "task registered"

# --- 4. テスト実行 ----------------------------------------------------------
if (-not $SkipTestRun) {
    Log "Running a test execution now..."
    schtasks /Run /TN "NikkeiNight"
    Start-Sleep -Seconds 5
    $logFile = "$env:USERPROFILE\Google ドライブ\nikkei_night_log.txt"
    if (Test-Path $logFile) {
        Log "--- last 10 log lines ---"
        Get-Content $logFile -Tail 10
    }
}

Log "DONE. 次回自動実行は 平日 08:00 JST です。"
Log "ログ: $env:USERPROFILE\Google ドライブ\nikkei_night_log.txt"
Log "最終成功記録: $env:USERPROFILE\Google ドライブ\nikkei_night_last_run.json"
