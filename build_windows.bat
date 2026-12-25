@echo off
rem 📌 単体 exe（dist\SofiaIME.exe）を作る
setlocal
cd /d %~dp0

if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv || python -m venv .venv
)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean SofiaIME.spec

echo.
echo できました: dist\SofiaIME.exe
pause
endlocal
