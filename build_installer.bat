@echo off
rem 📌 インストーラー（dist\SofiaIME-Setup-0.1.0.exe）を作る
rem 💡 先に build_windows.bat で dist\SofiaIME.exe を作っておく
setlocal
cd /d %~dp0

set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
if "%ISCC%"=="" (
    echo Inno Setup 6 が見つかりません。https://jrsoftware.org/isinfo.php から入れてください。
    pause
    exit /b 1
)
"%ISCC%" installer\SofiaIME.iss

echo.
echo できました: dist\SofiaIME-Setup-0.1.0.exe
pause
endlocal
