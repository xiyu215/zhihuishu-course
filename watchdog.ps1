﻿$ErrorActionPreference = 'SilentlyContinue'
$Root = $PSScriptRoot
$python = 'python'
$script = Join-Path $Root 'course.py'
Set-Location $Root
while ($true) {
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like '*course.py*' }
    if (-not $running) {
        $env:PYTHONIOENCODING = 'utf-8'
        Start-Process -FilePath $python -ArgumentList $script -WorkingDirectory $Root -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $Root 'course.out') -RedirectStandardError (Join-Path $Root 'course.err')
        Add-Content -Path (Join-Path $Root 'watchdog.log') -Value ((Get-Date).ToString('HH:mm:ss') + ' restarted course.py')
    }
    Start-Sleep -Seconds 45
}
