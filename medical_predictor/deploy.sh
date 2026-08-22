#!/usr/bin/env bash
# ==============================================================================
# Standalone VM Service Deployment Script for Medical Predictor
# ==============================================================================

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="medical_predictor.service"

# Find python/streamlit executable
if [ -f "$DIR/.venv/bin/streamlit" ]; then
    STREAMLIT_PATH="$DIR/.venv/bin/streamlit"
elif [ -f "$DIR/../.venv/bin/streamlit" ]; then
    STREAMLIT_PATH="$(cd "$DIR/.." && pwd)/.venv/bin/streamlit"
else
    STREAMLIT_PATH="$(which streamlit)"
fi

echo "Configuring $SERVICE_NAME on Cloud VM..."
sed -i "s|WorkingDirectory=.*|WorkingDirectory=$DIR|g" "$DIR/$SERVICE_NAME"
sed -i "s|ExecStart=.*|ExecStart=$STREAMLIT_PATH run app.py --server.headless=true --server.address=0.0.0.0 --server.port=8501|g" "$DIR/$SERVICE_NAME"
sed -i "s|User=.*|User=$USER|g" "$DIR/$SERVICE_NAME"

sudo cp "$DIR/$SERVICE_NAME" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

echo ""
echo "✅ Medical Predictor standalone service successfully deployed and running!"
echo "Status check: sudo systemctl status $SERVICE_NAME"
echo "View live logs: sudo journalctl -u $SERVICE_NAME -f"
