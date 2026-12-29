param([Parameter(Mandatory=$true)][string]$Revision,[Parameter(Mandatory=$true)][string]$ManifestHash,
      [ValidateSet('inverse','search','integration')][string]$Study='inverse')
$ErrorActionPreference='Stop'
if($Revision -notmatch '^[0-9a-f]{40}$'){throw 'Invalid revision'}
if($Study -eq 'search' -and $PSScriptRoot -ne 'D:\plymorph-experiments\search_shell_v1'){throw 'Use the dedicated D drive search folder'}
if($Study -eq 'integration' -and $PSScriptRoot -ne 'D:\plymorph-experiments\integration_shell_v1'){throw 'Use dedicated integration folder'}
Set-Location $PSScriptRoot
$project=Join-Path $env:USERPROFILE 'Desktop/plymorph/runs/aligned/full'
$base="https://raw.githubusercontent.com/rezaxr14/PlyMorph/$Revision/mechanics/${Study}_results/shell"
function Get-CheckedDeckFile($Name,$Hash){
 if(!(Test-Path $Name)){
  curl.exe --retry 3 --max-time 90 -fsSL "$base/$Name" -o "$Name.tmp"
  if($LASTEXITCODE -or (Get-FileHash "$Name.tmp").Hash -ne $Hash){throw "Download failed $Name"}
  Rename-Item -LiteralPath "$Name.tmp" -NewName $Name
 }
 if((Get-FileHash $Name).Hash -ne $Hash){throw "Mismatch $Name"}
}
Get-CheckedDeckFile 'manifest.json' $ManifestHash
$m=Get-Content manifest.json -Raw|ConvertFrom-Json
foreach($f in $m.source.psobject.Properties){
 if((Get-FileHash "$project/$($f.Name)").Hash -ne $f.Value){throw "Source mismatch $($f.Name)"}
}
$names=@($m.cases.psobject.Properties.Name)
if($Study -eq 'search'){
 if($names.Count -ne 28 -or ($names -notmatch '^(rect_(3[6-9]|4[0-3])|free_(73[1-5]|flow_73[1-5]_[012]))$')){throw 'Unexpected search cases'}
}elseif($Study -eq 'integration'){
 if($names.Count -ne 3 -or ($names -notmatch '^(s4r_half|s4_base|s4_half)$')){throw 'Unexpected integration cases'}
}else{
 if($names.Count -ne 5 -or ($names -notmatch '^73[1-5]$')){throw 'Unexpected inverse cases'}
}
function Confirm-ShellRun($Folder){
 foreach($file in 'runner.exit','solver.exit'){
  if(!(Test-Path "$Folder/$file") -or (Get-Content "$Folder/$file" -Raw).Trim() -ne '0'){throw "Check $Folder/$file"}
 }
 if(!(Select-String -Path "$Folder/model.sta" -Pattern '^\s*THE ANALYSIS HAS COMPLETED SUCCESSFULLY\s*$' -Quiet)){throw 'Incomplete analysis'}
 if(!(Test-Path "$Folder/results/reaction.csv")){throw 'Missing reaction history'}
 $summary=Get-Content "$Folder/results/summary.json" -Raw | ConvertFrom-Json
 $rows=@(Import-Csv "$Folder/results/reaction.csv")
 if($rows.Count -lt 2 -or $rows.Count -ne $summary.history_points){throw 'Incorrect history length'}
 $time=-1.0
 $peak=0.0
 foreach($row in $rows){
  foreach($field in 'step_time','displacement_mm','reaction_N'){
   if([string]::IsNullOrWhiteSpace($row.$field)){throw 'Missing field'}
   $value=[double]$row.$field
   if([double]::IsNaN($value) -or [double]::IsInfinity($value)){throw 'Invalid field'}
  }
  if([double]$row.step_time -le $time){throw 'Nonmonotone time'}
  $time=[double]$row.step_time
  $peak=[Math]::Max($peak,[double]$row.reaction_N)
 }
 if([double]$rows[0].step_time -ne 0 -or $time -ne 1 -or
    [Math]::Abs([double]$rows[-1].displacement_mm-3.0) -gt 1e-5 -or
    [Math]::Abs([double]$summary.last_displacement_mm-3.0) -gt 1e-5){throw 'Partial history'}
 if($peak -le 0 -or [Math]::Abs($peak-[double]$summary.peak_reaction_N) -gt 0.01 -or
    [Math]::Abs([double]$rows[-1].reaction_N-[double]$summary.last_reaction_N) -gt 0.01){throw 'History mismatch'}
}
foreach($seed in $names){Get-CheckedDeckFile "$seed.inp" $m.cases."$seed".deck}
foreach($seed in $names){
 if((Get-PSDrive D).Free -lt 15GB){throw 'D reserve reached'}
 $dir=Join-Path $PSScriptRoot "$seed"
 if(Test-Path "$dir/runner.exit"){
  if((Get-FileHash "$dir/model.inp").Hash -ne $m.cases."$seed".deck){throw 'Previous deck mismatch'}
  Confirm-ShellRun $dir
  continue
 }
 if(Test-Path $dir){throw "Review unfinished job $seed before resuming"}
 New-Item -Type Directory -Path $dir|Out-Null
 Copy-Item "$seed.inp" "$dir/model.inp"
 foreach($f in $m.source.psobject.Properties){
  Copy-Item "$project/$($f.Name)" $dir
  if((Get-FileHash "$dir/$($f.Name)").Hash -ne $f.Value){throw 'Copy mismatch'}
 }
 "Starting $seed at $(Get-Date -Format o)"
 $job=Start-Process cmd.exe -ArgumentList '/d /c run_reinforced.cmd > runner.log 2>&1' -WorkingDirectory $dir -WindowStyle Hidden -PassThru -Wait
 $job.ExitCode|Set-Content "$dir/runner.exit"
 Confirm-ShellRun $dir
 "Finished $seed with exit $($job.ExitCode)"
}
