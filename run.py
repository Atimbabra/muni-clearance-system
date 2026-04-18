"""
run.py
──────
Entry point for development.

Usage:
    python run.py

Production (Gunicorn):
    gunicorn "app:create_app('production')" --workers 4 --bind 0.0.0.0:8000
"""
import os
from app import create_app

app = create_app(os.environ.get('FLASK_ENV','production'))

if __name__ == '__main__':
    app.run()
