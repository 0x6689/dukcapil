$b='C:\Windows\Temp\hfup'
function W($m){ Add-Content "$b\bigkick2.log" ("[{0}] {1}" -f (Get-Date -Format 'MM-dd HH:mm:ss'),$m) }
$tok = ([regex]::Match((Get-Content "$b\kick2.ps1" -Raw), 'hf_[A-Za-z0-9]+')).Value
if(-not $tok){ W 'token not found'; exit }
$all = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*bigup2.py*' }
$hasA = $false; $hasB = $false
$all | ForEach-Object { if($_.CommandLine -like '*BIGUP_STREAM=A*'){$hasA=$true}; if($_.CommandLine -like '*BIGUP_STREAM=B*'){$hasB=$true} }
W ("check hasA=$hasA hasB=$hasB procs=" + @($all).Count)
if(-not $hasA){
  $psi=New-Object Diagnostics.ProcessStartInfo
  $psi.FileName='C:\py\python.exe'
  $psi.Arguments='-u "'+$b+'\bigup2.py" A'
  $psi.UseShellExecute=$false
  $psi.CreateNoWindow=$true
  $psi.EnvironmentVariables['HF_TOKEN']=$tok
  $psi.EnvironmentVariables['HF_HUB_DISABLE_XET']='1'
  $psi.EnvironmentVariables['PYTHONUNBUFFERED']='1'
  $psi.EnvironmentVariables['PYTHONFAULTHANDLER']='1'
  $psi.EnvironmentVariables['BIGUP_STREAM']='A'
  $p=[Diagnostics.Process]::Start($psi)
  W ('spawn A pid='+$p.Id)
}
if(-not $hasB){
  $psi=New-Object Diagnostics.ProcessStartInfo
  $psi.FileName='C:\py\python.exe'
  $psi.Arguments='-u "'+$b+'\bigup2.py" B'
  $psi.UseShellExecute=$false
  $psi.CreateNoWindow=$true
  $psi.EnvironmentVariables['HF_TOKEN']=$tok
  $psi.EnvironmentVariables['HF_HUB_DISABLE_XET']='1'
  $psi.EnvironmentVariables['PYTHONUNBUFFERED']='1'
  $psi.EnvironmentVariables['PYTHONFAULTHANDLER']='1'
  $psi.EnvironmentVariables['BIGUP_STREAM']='B'
  $p=[Diagnostics.Process]::Start($psi)
  W ('spawn B pid='+$p.Id)
}
