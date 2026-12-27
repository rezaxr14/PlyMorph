param(
  [ValidateSet('Standard','UserSubroutine')][string]$Mode='UserSubroutine',
  [string]$InstallClassicFrom
)
$ErrorActionPreference='Stop'
if($InstallClassicFrom){
  $installer=(Resolve-Path -LiteralPath $InstallClassicFrom).Path
  $signature=Get-AuthenticodeSignature -LiteralPath $installer
  $expectedHash='B3B75CA19EDBE3984BA17D3B1F651EDB660C4CEE20AC603B763162084AE807F5'
  if($signature.Status -ne 'Valid' -or
     $signature.SignerCertificate.Subject -notmatch 'CN=Intel Corporation(?:,|$)' -or
     (Get-FileHash -LiteralPath $installer).Hash -ne $expectedHash){
    throw 'Installer verification failed for the Intel Fortran 2024.0.2 offline package.'
  }
  $install=Start-Process -FilePath $installer -ArgumentList '-s -a --silent --eula accept' -WindowStyle Hidden -Wait -PassThru
  if($install.ExitCode -eq 3010){
    throw 'Intel Fortran installed and requested a restart. Rerun verification after restarting.'
  }
  if($install.ExitCode -ne 0){
    throw "Intel Fortran installer exited with code $($install.ExitCode)."
  }
}
$abaqus='C:\SIMULIA\Commands\abaqus.bat'
$vs='C:\Program Files (x86)\Microsoft Visual Studio\2019\Professional\VC\Auxiliary\Build\vcvars64.bat'
$run=Join-Path $PSScriptRoot ('runs\'+(Get-Date -Format yyyyMMdd-HHmmss)+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $run -Force | Out-Null
$batch=Join-Path $run 'run.cmd'
$lines=@('@echo off')
if($Mode -eq 'UserSubroutine'){
  $roots=@(
    'D:\plymorph-fortran\classic-2024.0.2\_installdir\compiler',
    ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')+'\Intel\oneAPI\compiler'),
    "$env:ProgramFiles\Intel\oneAPI\compiler"
  ) | Where-Object {Test-Path -LiteralPath $_}
  $compiler=foreach($root in $roots){
    Get-ChildItem -LiteralPath $root -Directory | Where-Object {
      (Test-Path -LiteralPath (Join-Path $_.FullName 'bin\ifort.exe')) -and
      (Test-Path -LiteralPath (Join-Path $_.FullName 'env\vars.bat'))
    }
  }
  $compiler=$compiler | Select-Object -First 1
  if(!$compiler){throw 'Intel Fortran Classic and its environment script were not found.'}
  $vars=Join-Path $compiler.FullName 'env\vars.bat'
  $lines+=@(('call "'+$vs+'"'),'if errorlevel 1 exit /b 1',('call "'+$vars+'" intel64'),'if errorlevel 1 exit /b 1','where ifort','if errorlevel 1 exit /b 1','ifort /QV','if errorlevel 1 exit /b 1')
  $flag='-user_std'
}else{
  $flag='-std'
}
$lines+=@(('call "'+$abaqus+'" verify '+$flag+' -retainFiles'),'exit /b %errorlevel%')
Set-Content -LiteralPath $batch -Value $lines -Encoding Ascii
Write-Output "Run folder $run"
$launch=Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList '/d /c run.cmd > verification.log 2>&1' -WorkingDirectory $run -WindowStyle Hidden -Wait -PassThru
$log=Get-Content -Raw -LiteralPath "$run\verification.log"
Write-Output $log
if($launch.ExitCode -ne 0 -or $log -notmatch '(?m)^\s*\.\.\.PASS\s*$'){
  throw "Abaqus verification did not report PASS. See $run\verification.log."
}

