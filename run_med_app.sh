#!/bin/bash
# Launcher for AP NEET UG MBBS & BDS Seat Predictor App
set -e

# Change to script directory
cd "$(dirname "$0")"

# Activate virtual environment if present
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Run Streamlit on port 8501 or user-defined port
PORT=${PORT:-8501}
echo "Starting AP NEET UG MBBS & BDS Seat Predictor on http://localhost:$PORT ..."
streamlit run ap_neet_app.py --server.port $PORT --server.address 0.0.0.0
