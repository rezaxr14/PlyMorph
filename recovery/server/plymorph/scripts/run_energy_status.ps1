foreach($n in @('1650','3300','4000','6600','1650_half')){
 $p="runs/energy_$n"
 Write-Output $p
 if(Test-Path "$p/model.msg"){Select-String -Path "$p/model.msg" -Pattern 'Inadmissible' -Context 0,1 | Select-Object -First 1 | ForEach-Object {$_.Line; $_.Context.PostContext}}
 if(Test-Path "$p/run-status.json"){Get-Content "$p/run-status.json"}
}
