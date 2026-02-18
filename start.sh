#!/bin/bash

echo "========================================="
echo "    OPUS WARS - Tactical Command"
echo "========================================="
echo ""
echo "Starting server..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install requirements if needed
if ! pip show flask &> /dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "Server starting on http://localhost:6500"
echo "Press Ctrl+C to stop"
echo ""

# Start the game
python app.py
