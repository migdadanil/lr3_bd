@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
if not exist .demo_initialized (
  .venv\Scripts\python.exe manage.py seed_demo
  type nul > .demo_initialized
)
echo Open http://127.0.0.1:8000/
echo Login: d_migda / DemoPass2026!
.venv\Scripts\python.exe manage.py runserver
pause
