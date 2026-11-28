#!/bin/bash
set -euo pipefail

# Ensure we are in the script's directory
cd "$(dirname "$0")"

# Check if venv exists, if not create it
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Run the bot
echo "Starting AquaDX Bot..."
python3 main.py