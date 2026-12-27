param([string]$Case='4000')
$ErrorActionPreference='Stop'
if($Case -notin '1650','3300','4000','6600','1650_half','bounded'){throw 'Unknown deck'}
$base=$PSScriptRoot
$template=if($Case -eq 'bounded'){'4000'}else{$Case}
$src=Join-Path $env:USERPROFILE "Desktop/plymorph/runs/energy_$template"
$dir=Join-Path $base $Case
New-Item -ItemType Directory -Path $dir|Out-Null
Set-Location $dir
$env:TEMP=$dir
$env:TMP=$dir
$unit=Join-Path $env:USERPROFILE 'Desktop/plymorph/runs/energy_unit'
Copy-Item "$base/mixed.for" energy.for
Copy-Item "$base/shear.for" driver.for
Copy-Item "$unit/aba_param.inc" aba_param.inc
Copy-Item "$unit/run.cmd" test.cmd
cmd.exe /d /c 'test.cmd > test.log 2>&1'
if($LASTEXITCODE){throw 'Shear verification failed'}
# Remove the local test stub before Abaqus compilation.
Rename-Item -LiteralPath aba_param.inc -NewName unit_stub.inc
Copy-Item energy.for umat.for
$deckPath=if($Case -eq 'bounded'){"$base/bounded.inp"}else{"$src/model.inp"}
$deck=Get-Content $deckPath -Raw
if(!$deck.Contains('79., 81.5, 106.3, 0.277, 0.5')){throw 'Unexpected constants'}
$deck.Replace('constants=13','constants=14').Replace('79., 81.5, 106.3, 0.277, 0.5','79., 81.5, 106.3, 0.277, 0.5, 0.788')|Set-Content model.inp -Encoding ascii
Copy-Item "$src/run.cmd" run.cmd
cmd.exe /d /c 'run.cmd > abaqus.log 2>&1'
$LASTEXITCODE|Set-Content solver.exit
if(Test-Path model.odb){
    $dst=if((Get-Content model.sta -Raw) -match 'HAS COMPLETED SUCCESSFULLY'){'results'}else{'results-partial'}
    (Get-Content "$src/extract.cmd" -Raw).Replace('model.odb results-partial',"model.odb $dst")|Set-Content extract.cmd -Encoding ascii
    cmd.exe /d /c 'extract.cmd > extract.log 2>&1'
    $LASTEXITCODE|Set-Content extract.exit
}
