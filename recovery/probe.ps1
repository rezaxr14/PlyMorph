$blob=[Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path recovery/check_odb.py)))
python recovery/remote.py ('Set-Location D:\plymorph-experiments\runs\ply_coverage\'+$args[0]+'; $env:TEMP=$PWD.Path;$env:TMP=$PWD.Path;[IO.File]::WriteAllBytes("$PWD/check.py",[Convert]::FromBase64String("'+$blob+'")); & C:\SIMULIA\Commands\abaqus.bat python check.py')
