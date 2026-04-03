#!/bin/bash
# Unix/Linux shell script to set Flask environment variables
# Run this file before starting the Flask app on macOS/Linux
# Usage: source FLASK_APP.sh

export FLASK_APP=run.py
export FLASK_ENV=development
export PYTHONPATH=$PWD

echo "Flask environment variables set!"
echo "Run: python run.py"

