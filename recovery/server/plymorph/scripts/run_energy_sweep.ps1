$ErrorActionPreference='Continue'
$root=(Get-Location).Path
$jobs=@()
foreach($name in @('1650','3300','4000','6600','1650_half')){
  $mesh=$name.Split('_')[0]
  $increment=if($name -eq '1650_half'){'half'}else{'standard'}
  $argsList=@('-NoProfile','-ExecutionPolicy','Bypass','-File',"$root\scripts\Run-Energy.ps1",'-InputDeck',"$root\abaqus\energy_$mesh.inp",'-RunDirectory',"$root\runs\energy_$name",'-Increment',$increment,'-Cpus','2','-ExtractPartial')
  $jobs+=Start-Process powershell.exe -ArgumentList $argsList -WindowStyle Hidden -RedirectStandardOutput "$root\runs\energy_$name.out" -RedirectStandardError "$root\runs\energy_$name.err" -PassThru
  if($jobs.Count -ge 2){foreach($job in $jobs){$job.WaitForExit()};$jobs=@()}
}
foreach($job in $jobs){$job.WaitForExit()}
