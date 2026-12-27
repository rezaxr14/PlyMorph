$ErrorActionPreference='Stop'
Set-Location D:\plymorph-experiments\backup
if(Test-Path status.json){
 $status=Get-Content status.json -Raw | ConvertFrom-Json
 if(Get-Process -Id $status.pid -ErrorAction SilentlyContinue){throw 'Uploader running'}
}
$rsa=[Security.Cryptography.RSACryptoServiceProvider]::new()
$rsa.FromXmlString([Net.NetworkCredential]::new('k',(Get-Content key.dpapi|ConvertTo-SecureString)).Password)
Remove-Item -LiteralPath D:/plymorph-experiments/backup/key.dpapi
$token=[Text.Encoding]::UTF8.GetString($rsa.Decrypt([Convert]::FromBase64String('CIPHER'),$true))
if(!$token.StartsWith('hf_')){throw 'Missing credential'}
$token|ConvertTo-SecureString -AsPlainText -Force|ConvertFrom-SecureString|Set-Content credential.dpapi
@"
Set-Location D:\plymorph-experiments\backup
`$env:TEMP=`$PWD.Path
`$env:TMP=`$PWD.Path
`$secure=Get-Content credential.dpapi|ConvertTo-SecureString
`$env:HF_TOKEN=[Net.NetworkCredential]::new('hf',`$secure).Password
Remove-Item -LiteralPath D:\plymorph-experiments\backup\credential.dpapi
./venv/Scripts/python.exe hub_upload.py > upload.log 2>&1
`$LASTEXITCODE|Set-Content upload.exit
"@ | Set-Content launch.ps1 -Encoding ASCII
$cmd="powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File D:\plymorph-experiments\backup\launch.ps1"
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine=$cmd;CurrentDirectory=$PWD.Path} | Select-Object ProcessId,ReturnValue
