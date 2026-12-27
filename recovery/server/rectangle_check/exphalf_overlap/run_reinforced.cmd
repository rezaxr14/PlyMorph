@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2019\Professional\VC\Auxiliary\Build\vcvars64.bat"
if errorlevel 1 exit /b 1
call "C:\Program Files (x86)\Intel\oneAPI\compiler\2024.0\env\vars.bat" intel64
if errorlevel 1 exit /b 1
set "TEMP=%CD%"
set "TMP=%CD%"
call C:\SIMULIA\Commands\abaqus.bat job=model input=model.inp user=umat.for cpus=2 scratch=. interactive > abaqus.log 2>&1
echo %errorlevel% > solver.exit
findstr /C:"COMPLETED SUCCESSFULLY" model.sta || exit /b 1
call C:\SIMULIA\Commands\abaqus.bat python extract_progressive.py model.odb results > extraction.log 2>&1
exit /b %errorlevel%
