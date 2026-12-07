@echo off
REM ==== Same as run_app.bat but over HTTPS so a phone can use its camera + motion sensors ====
cd /d "%~dp0"
if not exist .venv ( py -3 -m venv .venv || python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -r requirements.txt
echo.
echo On the phone (same Wi-Fi) open  https://YOUR-LAPTOP-IP:5000/capture  and accept the certificate warning.
python webapp\server.py --https
pause
