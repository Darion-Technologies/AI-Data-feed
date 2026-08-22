#!/usr/bin/env bash
# ==============================================================================
# Installs and starts the AP NEET UG Seat Predictor systemd service on a Cloud VM
# ==============================================================================

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="ap-neet-predictor.service"

echo "Configuring $SERVICE_NAME for persistent background execution on VM..."

# Update WorkingDirectory and ExecStart dynamically
sed -i "s|WorkingDirectory=.*|WorkingDirectory=$DIR|g" "$DIR/$SERVICE_NAME"
sed -i "s|ExecStart=.*|ExecStart=$DIR/.venv/bin/streamlit run ap_neet_app.py --server.headless=true --server.address=0.0.0.0 --server.port=8501|g" "$DIR/$SERVICE_NAME"
sed -i "s|User=.*|User=$USER|g" "$DIR/$SERVICE_NAME"

# Copy service to systemd
sudo cp "$DIR/$SERVICE_NAME" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

echo ""
echo "✅ AP NEET UG MBBS & BDS Seat Predictor successfully deployed and started on VM!"
echo "Status check: sudo systemctl status $SERVICE_NAME"
echo "View live logs: sudo journalctl -u $SERVICE_NAME -f"
echo "Access in browser (via SSH tunnel): http://localhost:8501"
