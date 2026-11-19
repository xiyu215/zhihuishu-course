# 一键启动自动播放：右键 -> 使用 PowerShell 运行，或
# powershell -ExecutionPolicy Bypass -File D:\wpx\dsh\zhihuishu-course\start.ps1
$ErrorActionPreference = 'SilentlyContinue'
Set-Location 'D:\wpx\dsh\zhihuishu-course'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host '== 1. 清理旧进程 ==' -ForegroundColor Cyan
Get-Process python | ForEach-Object { Stop-Process -Id $_.Id -Force; Write-Host ('  停止 python ' + $_.Id) }
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -like '*watchdog.ps1*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host ('  停止旧 watchdog ' + $_.ProcessId) }
Start-Sleep -Seconds 2

Write-Host '== 2. 检查浏览器 ==' -ForegroundColor Cyan
$edge = Get-Process msedge | Where-Object { $_.MainWindowTitle -like '*智慧树*' }
if (-not $edge) {
    Write-Host '  !! 没找到标题含「智慧树」的 Edge 窗口。' -ForegroundColor Red
    Write-Host '     请先在 Edge 里打开课程页并停在要播放的那一节，再运行本脚本。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
}
Write-Host ('  已找到: ' + $edge.MainWindowTitle) -ForegroundColor Green

Write-Host '== 3. 启动播放脚本 ==' -ForegroundColor Cyan
Start-Process -FilePath 'python' -ArgumentList 'D:\wpx\dsh\zhihuishu-course\course.py' -WorkingDirectory 'D:\wpx\dsh\zhihuishu-course' -WindowStyle Hidden `
    -RedirectStandardOutput 'D:\wpx\dsh\zhihuishu-course\course.out' -RedirectStandardError 'D:\wpx\dsh\zhihuishu-course\course.err'
Start-Sleep -Seconds 2

Write-Host '== 4. 启动守护进程 watchdog ==' -ForegroundColor Cyan
Start-Process -FilePath 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' `
    -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'D:\wpx\dsh\zhihuishu-course\watchdog.ps1' -WindowStyle Hidden

Start-Sleep -Seconds 12
Write-Host ''
Write-Host '== 启动完成，最近日志 ==' -ForegroundColor Cyan
Get-Content 'D:\wpx\dsh\zhihuishu-course\course.log' -Encoding UTF8 -Tail 6 | ForEach-Object { Write-Host '  ' + $_ }
Write-Host ''
Write-Host '进度随时看: powershell -ExecutionPolicy Bypass -File D:\wpx\dsh\zhihuishu-course\progress.ps1'
Write-Host '要停止:     powershell -ExecutionPolicy Bypass -File D:\wpx\dsh\zhihuishu-course\stop.ps1'
