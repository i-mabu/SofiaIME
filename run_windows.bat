@echo off
rem 📌 ソースから直接起動する
setlocal
cd /d %~dp0
if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv || python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)
.venv\Scripts\python.exe main.py --show
endlocal
