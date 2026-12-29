# Exercise the launcher's validator without running the launcher or Abaqus.
$ErrorActionPreference='Stop'
$script=[scriptblock]::Create((Get-Content "$PSScriptRoot/run_inverse_shell.ps1" -Raw))
$fn=$script.Ast.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Confirm-ShellRun'},$true)
. ([scriptblock]::Create($fn.Extent.Text))
$folder=Join-Path $PSScriptRoot '../.venv/shell_validator_test'
$fixture=Join-Path $PSScriptRoot 'inverse_results/verified/731'
New-Item -ItemType Directory -Force "$folder/results" | Out-Null
function Reset-Fixture {
 Copy-Item "$fixture/reaction.csv","$fixture/summary.json" "$folder/results" -Force
 '0'|Set-Content "$folder/solver.exit"
 '0'|Set-Content "$folder/runner.exit"
 ' THE ANALYSIS HAS COMPLETED SUCCESSFULLY'|Set-Content "$folder/model.sta"
}
function Test-Rejection($Change){
 Reset-Fixture
 & $Change
 try {Confirm-ShellRun $folder} catch {Write-Output "Rejected $($_.Exception.Message)"; return}
 throw 'Invalid fixture accepted'
}
Reset-Fixture
Confirm-ShellRun $folder
Test-Rejection {'1'|Set-Content "$folder/solver.exit"}
Test-Rejection {'THE ANALYSIS HAS NOT BEEN COMPLETED SUCCESSFULLY'|Set-Content "$folder/model.sta"}
Test-Rejection {Get-Content "$fixture/reaction.csv" -First 10|Set-Content "$folder/results/reaction.csv"}
Test-Rejection {(Get-Content "$fixture/reaction.csv" -Raw).Replace('1.0,3.0,17524','1.0,2.9,17524')|Set-Content "$folder/results/reaction.csv"}
Test-Rejection {(Get-Content "$fixture/reaction.csv" -Raw).Replace('1.0,3.0,17524','1.0,3.0,27524')|Set-Content "$folder/results/reaction.csv"}
Reset-Fixture
'Validator tests passed'
