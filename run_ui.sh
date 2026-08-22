#!/usr/bin/env bash
# Script to launch the PDF to Tabular & AI Dataset Studio Web UI

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ -f ".venv/bin/streamlit" ]; then
    .venv/bin/streamlit run app.py
elif command -v streamlit &> /dev/null; then
    streamlit run app.py
else
    echo "Error: Streamlit is not installed in the virtual environment. Please run: pip install -r requirements.txt"
    exit 1
fi
