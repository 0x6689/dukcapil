$ErrorActionPreference='SilentlyContinue'
$running = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*refix.py*' }
if ($running) { exit }
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = 'python'
$psi.Arguments = 'C:\Windows\Temp\hfup\refix.py'
$psi.UseShellExecute = $false
$psi.CreateNoWindow = $true
$psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
[System.Diagnostics.Process]::Start($psi) | Out-Null
