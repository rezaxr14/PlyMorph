param(
  [ValidateSet('elastic','progressive')][string]$Case='progressive',
  [ValidateSet('immediate','lagged')][string]$DamageTiming='immediate',
  [ValidateSet('standard','half')][string]$Increment='standard',
  [ValidateRange(1,24)][int]$Cpus=2,
  [string]$RunDirectory,
  [switch]$ExtractPartial,
  [switch]$StatusOnly
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
function Get-ProgressiveStatus([string]$Directory){
  $sta=Join-Path $Directory 'model.sta'
  $state='no_status'
  $last=$null
  if(Test-Path -LiteralPath $sta){
    $content=Get-Content -LiteralPath $sta -Raw
    if($content -match 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'){$state='completed'}
    elseif($content -match 'THE ANALYSIS HAS NOT BEEN COMPLETED|THE ANALYSIS HAS BEEN TERMINATED|ANALYSIS TERMINATED'){$state='aborted'}
    else{$state='incomplete'}
    $numeric=@(Get-Content -LiteralPath $sta | Where-Object {$_ -match '^\s*\d+\s+\d+\s+\d+\s+\d+\s+[-+\d.]'})
    if($numeric.Count){$last=$numeric[-1].Trim()}
  }
  [pscustomobject]@{solver_state=$state; last_status_row=$last}
}
if($StatusOnly){
  if(!$RunDirectory){throw '-StatusOnly requires -RunDirectory.'}
  Get-ProgressiveStatus (Resolve-Path -LiteralPath $RunDirectory).Path | ConvertTo-Json
  return
}
if(!$RunDirectory){
  $RunDirectory=Join-Path $root ('artifacts\abaqus-pda\'+(Get-Date -Format yyyyMMdd-HHmmss)+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))
}
New-Item -ItemType Directory -Force -Path $RunDirectory | Out-Null
$RunDirectory=(Resolve-Path -LiteralPath $RunDirectory).Path
if(@(Get-ChildItem -LiteralPath $RunDirectory -Filter 'model.*' -ErrorAction SilentlyContinue).Count){
  throw 'Run directory already contains model files. Choose a fresh directory.'
}
$deck=if($Case -eq 'elastic'){'elastic_pda_check.inp'}else{'open_hole_pda.inp'}
$content=Get-Content -LiteralPath (Join-Path $root "abaqus\$deck") -Raw
if($Increment -eq 'half' -and $Case -eq 'progressive'){
  if(!$content.Contains('0.00001, 1., 1.e-9, 0.0025') -or !$content.Contains('*Output, field, frequency=25')){
    throw 'Expected progressive increment and output settings were not found.'
  }
  $content=$content.Replace('0.00001, 1., 1.e-9, 0.0025','0.00001, 1., 1.e-9, 0.00125').Replace('*Output, field, frequency=25','*Output, field, frequency=50')
}
Set-Content -LiteralPath (Join-Path $RunDirectory 'model.inp') -Value $content -Encoding Ascii
$umat=if($DamageTiming -eq 'lagged'){'puck_lh_lagged.for'}else{'puck_lh_umat.for'}
Copy-Item -LiteralPath (Join-Path $root "abaqus\$umat") -Destination (Join-Path $RunDirectory 'umat.for')
$vs='C:\Program Files (x86)\Microsoft Visual Studio\2019\Professional\VC\Auxiliary\Build\vcvars64.bat'
$vars=Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')+'\Intel\oneAPI\compiler\2024.0') 'env\vars.bat'
$abaqus='C:\SIMULIA\Commands\abaqus.bat'
$setup=@('@echo off',('call "'+$vs+'"'),'if errorlevel 1 exit /b 1',
  ('call "'+$vars+'" intel64'),'if errorlevel 1 exit /b 1')
$lines=$setup+@(('call "'+$abaqus+'" job=model input=model.inp user=umat.for cpus='+$Cpus+' interactive'),'exit /b %errorlevel%')
Set-Content -LiteralPath (Join-Path $RunDirectory 'run.cmd') -Value $lines -Encoding Ascii
Write-Output "Run folder $RunDirectory"
$p=Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList '/d /c run.cmd > abaqus.log 2>&1' -WorkingDirectory $RunDirectory -WindowStyle Hidden -Wait -PassThru
$status=Get-ProgressiveStatus $RunDirectory
$success=($p.ExitCode -eq 0 -and $status.solver_state -eq 'completed')
$extractCode=$null
$partial=$false
$odb=Join-Path $RunDirectory 'model.odb'
if(($success -or $ExtractPartial) -and (Test-Path -LiteralPath $odb)){
  $partial=!$success
  $destination=if($partial){'results-partial'}else{'results'}
  $extractor=Join-Path $root 'abaqus\extract_progressive.py'
  $extractLines=$setup+@(('call "'+$abaqus+'" python "'+$extractor+'" model.odb '+$destination),'exit /b %errorlevel%')
  Set-Content -LiteralPath (Join-Path $RunDirectory 'extract.cmd') -Value $extractLines -Encoding Ascii
  $ep=Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList '/d /c extract.cmd > extract.log 2>&1' -WorkingDirectory $RunDirectory -WindowStyle Hidden -Wait -PassThru
  $extractCode=$ep.ExitCode
  if($partial){
    New-Item -ItemType Directory -Force -Path (Join-Path $RunDirectory $destination) | Out-Null
    Set-Content -LiteralPath (Join-Path $RunDirectory "$destination\PARTIAL.txt") -Value 'Partial ODB extraction from an unsuccessful solver run. Peak is provisional.' -Encoding Ascii
  }
}
$metadata=[ordered]@{case=$Case; damage_timing=$DamageTiming; increment=$Increment; solver_state=$status.solver_state
  last_status_row=$status.last_status_row; solver_exit_code=$p.ExitCode; solver_success=$success
  extraction_exit_code=$extractCode; partial_extraction=$partial}
$metadata | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $RunDirectory 'run-status.json') -Encoding utf8
if(!$success){throw "Abaqus did not complete successfully. See $RunDirectory (partial extraction requested: $ExtractPartial)."}
if($extractCode -ne 0 -or !(Test-Path -LiteralPath (Join-Path $RunDirectory 'results\summary.json'))){
  throw "Extraction failed. See $RunDirectory"
}
Write-Output "Completed and extracted results in $RunDirectory\results"
