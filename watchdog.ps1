$ErrorActionPreference = 'SilentlyContinue'
$python = 'python'
$script = 'D:\wpx\dsh\zhihuishu-course\course.py'
Set-Location 'D:\wpx\dsh\zhihuishu-course'
while ($true) {
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like '*course.py*' }
    if (-not $running) {
        $env:PYTHONIOENCODING = 'utf-8'
        Start-Process -FilePath $python -ArgumentList $script -WorkingDirectory 'D:\wpx\dsh\zhihuishu-course' -WindowStyle Hidden `
            -RedirectStandardOutput 'D:\wpx\dsh\zhihuishu-course\course.out' -RedirectStandardError 'D:\wpx\dsh\zhihuishu-course\course.err'
        Add-Content -Path 'D:\wpx\dsh\zhihuishu-course\watchdog.log' -Value ((Get-Date).ToString('HH:mm:ss') + ' restarted course.py')
    }
    Start-Sleep -Seconds 45
}
