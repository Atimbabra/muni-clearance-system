#!/bin/bash
echo "================================================"
echo " Muni University Arua - Clearance System Setup"
echo "================================================"

echo "[1/5] Creating virtual environment..."
python3 -m venv venv || { echo "ERROR: Python 3 not found."; exit 1; }

echo "[2/5] Activating virtual environment..."
source venv/bin/activate

echo "[3/5] Installing packages..."
pip install -r requirements.txt || { echo "ERROR: pip install failed."; exit 1; }

echo "[4/5] Initialising database..."
export FLASK_APP=run.py
export FLASK_ENV=development
flask db init
flask db migrate -m "Initial migration"
flask db upgrade

echo "[5/5] Done!"
echo ""
echo "================================================"
echo " Run the app with:"
echo "   source venv/bin/activate"
echo "   python run.py"
echo ""
echo " Then open: http://localhost:5000"
echo "================================================"
