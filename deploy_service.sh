#!/usr/bin/env bash
# ==============================================================================
# Installs and starts the PDF Converter systemd background service on a Cloud VM
# ==============================================================================

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="pdf-converter.service"

echo "Configuring $SERVICE_NAME for persistent background execution on VM..."

# Update WorkingDirectory and ExecStart in service file dynamically
sed -i "s|WorkingDirectory=.*|WorkingDirectory=$DIR|g" "$DIR/$SERVICE_NAME"
sed -i "s|ExecStart=.*|ExecStart=$DIR/.venv/bin/streamlit run app.py --server.headless=true --server.address=0.0.0.0 --server.port=8501|g" "$DIR/$SERVICE_NAME"
sed -i "s|User=.*|User=$USER|g" "$DIR/$SERVICE_NAME"

# Copy service to systemd
sudo cp "$DIR/$SERVICE_NAME" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

echo ""
echo "✅ Service successfully deployed and started!"
echo "Status check: sudo systemctl status $SERVICE_NAME"
echo "View live logs: sudo journalctl -u $SERVICE_NAME -f"
