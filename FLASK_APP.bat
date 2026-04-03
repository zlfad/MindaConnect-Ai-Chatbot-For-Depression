@echo off
REM Windows batch file to set Flask environment variables
REM Run this file before starting the Flask app on Windows

set FLASK_APP=run.py
set FLASK_ENV=development
set PYTHONPATH=%CD%

echo Flask environment variables set!
echo Run: python run.py

