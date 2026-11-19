﻿# 查看课程进度（源码模式）：powershell -ExecutionPolicy Bypass -File .\progress.ps1
$ErrorActionPreference = 'SilentlyContinue'
$Root = $PSScriptRoot
$idx = Get-Content (Join-Path $Root 'last_idx.txt')
$total = 0
$cfgPath = Join-Path $Root 'config.json'
if (Test-Path $cfgPath) {
    try { $total = [int](Get-Content $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json).total_sections } catch { $total = 0 }
}
$lines = Get-Content (Join-Path $Root 'course.log') -Encoding UTF8 -Tail 6
$proc = Get-Process python | Select-Object -First 1
$alive = if ($proc) { '运行中 (PID ' + $proc.Id + ')' } else { '未运行' }
Write-Host ''
if ($total -gt 0) {
    Write-Host ("当前进度: 第 {0} / {1} 节" -f ([int]$idx + 1), $total)
    Write-Host ("剩余: {0} 节" -f ($total - [int]$idx - 1))
} else {
    Write-Host ("当前进度: 第 {0} 节（config.json 未设置总节数）" -f ([int]$idx + 1))
}
Write-Host ("脚本状态: {0}" -f $alive)
Write-Host ''
Write-Host '--- 最近日志 ---'
$lines | ForEach-Object { Write-Host '  ' + $_ }
Write-Host ''
Write-Host ('详细日志: ' + (Join-Path $Root 'course.log') + '   截图: ' + (Join-Path $Root 'shots'))
Write-Host ''
