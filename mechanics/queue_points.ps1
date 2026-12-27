$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
foreach($case in 731..735){
 $folder=Join-Path $PSScriptRoot "$case"
 $end=(Get-Date).AddHours(36)
 while(!(Test-Path "$folder/runner.exit")){
  if((Get-Date) -gt $end){throw "Timed out waiting for $case"}
  Start-Sleep -Seconds 60
 }
 if([int](Get-Content "$folder/runner.exit") -ne 0 -or [int](Get-Content "$folder/solver.exit") -ne 0){
  Write-Output "Skipping unsuccessful solver $case"
  continue
 }
 if(!(Select-String -Path "$folder/model.sta" -SimpleMatch 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){
  throw "Inconsistent completion for $case"
 }
 if(Test-Path "$folder/points.json"){continue}
 $env:TEMP=$folder
 $env:TMP=$folder
 $p=Start-Process cmd.exe -ArgumentList '/d /c C:\SIMULIA\Commands\abaqus.bat python ..\verify_shell_points.py > points.log 2>&1' -WorkingDirectory $folder -WindowStyle Hidden -PassThru -Wait
 $p.ExitCode|Set-Content "$folder/points.exit"
 Write-Output "$case points check $($p.ExitCode)"
}
