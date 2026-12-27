param([Parameter(Mandatory=$true)][string]$Revision,[Parameter(Mandatory=$true)][string]$ManifestHash)
$ErrorActionPreference='Stop'
if($Revision -notmatch '^[0-9a-f]{40}$'){throw 'Invalid revision'}
Set-Location $PSScriptRoot
$project=Join-Path $env:USERPROFILE 'Desktop/plymorph/runs/aligned/full'
$base="https://raw.githubusercontent.com/rezaxr14/PlyMorph/$Revision/mechanics/inverse_results/shell"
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
foreach($seed in 731..735){Get-CheckedDeckFile "$seed.inp" $m.cases."$seed".deck}
foreach($seed in 731..735){
 if((Get-PSDrive D).Free -lt 15GB){throw 'D reserve reached'}
 $dir=Join-Path $PSScriptRoot "$seed"
 if(Test-Path "$dir/runner.exit"){continue}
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
 "Finished $seed with exit $($job.ExitCode)"
}
