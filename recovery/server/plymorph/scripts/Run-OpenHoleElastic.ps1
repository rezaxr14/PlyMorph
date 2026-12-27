param(
  [ValidateRange(4,100)][int]$Rings=24,
  [ValidateRange(1,16)][int]$Cpus=2
)
$ErrorActionPreference='Stop'
$run=Join-Path $PSScriptRoot ('runs\open-hole-'+(Get-Date -Format yyyyMMdd-HHmmss)+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $run -Force | Out-Null
$deck=Join-Path $run 'open_hole_elastic.inp'
& python (Join-Path $PSScriptRoot 'open_hole_elastic.py') $deck --rings $Rings
if($LASTEXITCODE -ne 0){throw "Input generation failed in $run."}
Write-Output "Run folder $run"
Push-Location -LiteralPath $run
try {
  $solver=Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList "/d /c C:\SIMULIA\Commands\abaqus.bat job=open_hole_elastic cpus=$Cpus interactive > abaqus.log 2>&1" -WorkingDirectory $run -WindowStyle Hidden -Wait -PassThru
  $status=Join-Path $run 'open_hole_elastic.sta'
  if($solver.ExitCode -ne 0 -or !(Test-Path -LiteralPath $status) -or
     !(Select-String -LiteralPath $status -SimpleMatch 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){
    throw "Open-hole analysis did not complete. See $run\abaqus.log."
  }
  Get-Content -LiteralPath $status -Tail 8
} finally {
  Pop-Location
}
