$project=$PWD.Path
$root="D:\plymorph-experiments\runs\ply_coverage"
$jobs=foreach($name in $cases){
 $src="$project\runs\aligned\$name"
 $d=(New-Item -ItemType Directory -Path "$root\${label}_$name").FullName
 $env:TEMP=$d
 $env:TMP=$d
 Set-Location $d
 $meta=Get-Content "$src/inputs.json" -Raw|ConvertFrom-Json
 foreach($h in $meta.hashes.PSObject.Properties){
  if((Get-FileHash "$src/$($h.Name)").Hash -ne $h.Value){throw 'Source mismatch'}
  if($h.Name -ne 'model.inp'){Copy-Item "$src/$($h.Name)" $d}
 }
 $a=Get-Content "$src/model.inp" -Raw
 $a=$a.Substring(0,$a.IndexOf('*Element Output'))+"*Element Output, directions=YES, ALLSECTIONPTS`nSDV`n*End Step`n"
 if($pilot){$a=$a.Replace('0.00001, 1.,','0.00001, 0.00001,').Replace('GRIP_RIGHT, 1, 1, 3.0','GRIP_RIGHT, 1, 1, 0.00003')}
 [IO.File]::WriteAllText("$d/model.inp",$a)
 $meta.hashes.'model.inp'=(Get-FileHash model.inp).Hash.ToLower()
 if($pilot){$meta.target_mm=0.00003}
 $meta.variant=$label
 $meta|ConvertTo-Json|Set-Content inputs.json -Encoding ascii
 Start-Process cmd.exe -ArgumentList '/c run_reinforced.cmd' -WorkingDirectory $d -WindowStyle Hidden -PassThru
}
foreach($j in $jobs){$j.WaitForExit();$j.ExitCode}
