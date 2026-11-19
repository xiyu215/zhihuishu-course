# 查看课程进度：powershell -ExecutionPolicy Bypass -File D:\wpx\dsh\zhihuishu-course\progress.ps1
$ErrorActionPreference = 'SilentlyContinue'
$idx = Get-Content 'D:\wpx\dsh\zhihuishu-course\last_idx.txt'
$total = 59
$lines = Get-Content 'D:\wpx\dsh\zhihuishu-course\course.log' -Encoding UTF8 -Tail 6
$proc = Get-Process python | Select-Object -First 1
$alive = if ($proc) { '运行中 (PID ' + $proc.Id + ')' } else { '未运行' }
Write-Host ''
Write-Host ("当前进度: 第 {0} / {1} 节" -f ([int]$idx + 1), $total)
Write-Host ("脚本状态: {0}" -f $alive)
Write-Host ("剩余: {0} 节" -f ($total - [int]$idx - 1))
Write-Host ''
Write-Host '--- 最近日志 ---'
$lines | ForEach-Object { Write-Host '  ' + $_ }
Write-Host ''
Write-Host '详细日志: D:\wpx\dsh\zhihuishu-course\course.log   截图: D:\wpx\dsh\zhihuishu-course\shots\'
