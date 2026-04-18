@echo off
echo.
echo ============================================================
echo   Muni University Arua - Online Clearance System v4.0
echo ============================================================
echo.
echo [1/5] Creating virtual environment...
python -m venv venv
call venv\Scripts\activate.bat
echo [2/5] Installing packages...
pip install -r requirements.txt
echo [3/5] Environment ready - edit .env to add email settings
echo [4/5] Setting up database...
set FLASK_APP=run.py
flask db init
flask db migrate -m "initial migration"
flask db upgrade
echo [5/5] Starting server...
echo.
echo  Open browser at: http://localhost:5000
echo  Admin: admin@muni.ac.ug / Admin@1234
echo.
python run.py
