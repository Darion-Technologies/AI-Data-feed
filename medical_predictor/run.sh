#!/usr/bin/env bash
# ==============================================================================
# Standalone Launcher for AP NEET UG MBBS & BDS Seat Predictor
# ==============================================================================

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Check parent or local venv
if [ -d ".venv" ]; then
    source .venv/bin/activate
elif [ -d "../.venv" ]; then
    source ../.venv/bin/activate
fi

PORT=${PORT:-8501}
echo "Starting AP NEET UG Seat Predictor on http://localhost:$PORT ..."
streamlit run app.py --server.port $PORT --server.address 0.0.0.0
