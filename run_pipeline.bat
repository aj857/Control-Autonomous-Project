@echo off
REM ==== Re-run every experiment from the raw data (about 5 minutes) ====
cd /d "%~dp0"
if not exist .venv ( py -3 -m venv .venv || python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -r requirements.txt
python -m vislam.pipeline --dataset datasets\room_run1
python tools\run_benchmark.py 5
python tools\detector_tests.py
python tools\sensitivity.py
python tests\run_tests.py
pause
