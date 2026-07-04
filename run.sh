#!/bin/bash
# Script to easily run the Agentic AI Equity Research Platform locally

echo "==========================================================="
echo " Starting Agentic AI Equity Research Platform"
echo "==========================================================="

# Ensure we are in the project directory where the script is located
cd "$(dirname "$0")"

# 1. Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed or not in your PATH."
    exit 1
fi

# 2. Setup Virtual Environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment '.venv'..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

# 3. Install Dependencies
echo "Installing/verifying dependencies..."
pip install -q -r requirements.txt

# 4. Start the Application
echo "Starting the application..."
echo "👉 The web dashboard will be available at: http://localhost:8000"
echo "👉 The API documentation will be at:       http://localhost:8000/docs"
echo "Press Ctrl+C to stop the server."
echo "==========================================================="

uvicorn backend.app.main:app --reload --port 8000
