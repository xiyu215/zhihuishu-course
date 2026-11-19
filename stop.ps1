# 停止自动播放：powershell -ExecutionPolicy Bypass -File D:\wpx\dsh\zhihuishu-course\stop.ps1
$ErrorActionPreference = 'SilentlyContinue'
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -like '*watchdog.ps1*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host ('停止 watchdog ' + $_.ProcessId) }
Get-Process python | ForEach-Object { Stop-Process -Id $_.Id -Force; Write-Host ('停止 python ' + $_.Id) }
Write-Host '已全部停止（可见 Edge 里的课程不会被关闭）'
