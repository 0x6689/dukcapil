$b='C:\Windows\Temp\hfup'
function W($m){ Add-Content "$b\bigkick.log" ("[{0}] {1}" -f (Get-Date -Format 'MM-dd HH:mm:ss'),$m) }
$running = $false
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ForEach-Object {
  if($_.CommandLine -like '*bigup.py*'){ $running = $true }
}
if($running){ exit }
$d = Select-String -Path "$b\bigup.log" -Pattern 'BIGUP ALL DONE' -ErrorAction SilentlyContinue
if($d){ W 'all-done, skip spawn'; exit }
if(-not (Test-Path "$b\bigup.py")){ W 'bigup.py missing'; exit }
if(Test-Path "$b\bigup.fault.log"){ }
W 'spawn bigup'
$psi=New-Object Diagnostics.ProcessStartInfo
$psi.FileName='C:\py\python.exe'
$psi.Arguments='-u "'+$b+'\bigup.py"'
$psi.UseShellExecute=$false
$psi.CreateNoWindow=$true
$psi.WindowStyle='Hidden'
$tok = ([regex]::Match((Get-Content "$b\kick2.ps1" -Raw), 'hf_[A-Za-z0-9]+')).Value
if(-not $tok){ W 'token not found in kick2.ps1'; exit }
$psi.EnvironmentVariables['HF_TOKEN']=$tok
$psi.EnvironmentVariables['HF_HUB_DISABLE_XET']='1'
$psi.EnvironmentVariables['PYTHONUNBUFFERED']='1'
$psi.EnvironmentVariables['PYTHONFAULTHANDLER']='1'
$p=[Diagnostics.Process]::Start($psi)
W ('pid='+$p.Id)
