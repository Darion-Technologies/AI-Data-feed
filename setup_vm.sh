#!/usr/bin/env bash
# ==============================================================================
# Cloud VM Automated Setup & Provisioning Script
# Prepares a remote Linux VM (Ubuntu/Debian) for PDF to AI Converter
# Configures Swap Memory (Low-RAM safety) and Tesseract OCR
# ==============================================================================

set -e

echo "======================================================="
echo "  🚀 Starting Cloud VM Setup for PDF to AI Studio"
echo "======================================================="

# 1. Update package list and install system dependencies
echo "[1/4] Installing system packages & OCR binaries..."
sudo apt-get update -y
sudo apt-get install -y \
    python3 \
    python3-venv \
    python3-pip \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libgl1 \
    curl \
    git

# 2. Configure 4GB Swap Space if current swap is insufficient (prevents OOM on low-RAM VMs)
echo "[2/4] Checking and configuring Swap Memory for Low-RAM protection..."
SWAP_TOTAL=$(free -m | awk '/^Swap:/ {print $2}')
if [ "$SWAP_TOTAL" -lt 2000 ]; then
    echo "  -> Swap is low (${SWAP_TOTAL}MB). Allocating 4GB swap space on VM..."
    sudo swapoff -a || true
    sudo fallocate -l 4G /swapfile || sudo dd if=/dev/zero of=/swapfile bs=1M count=4096
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    if ! grep -q "/swapfile" /etc/fstab; then
        echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
    fi
    echo "  -> 4GB Swap configured successfully!"
else
    echo "  -> Adequate Swap already present (${SWAP_TOTAL}MB)."
fi

# 3. Create Python Virtual Environment
echo "[3/4] Initializing Python Virtual Environment (.venv)..."
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

# 4. Install Python Dependencies
echo "[4/4] Installing Python requirements..."
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo ""
echo "======================================================="
echo "  ✅ Cloud VM Setup Complete!"
echo "======================================================="
echo "To start the Studio Web UI on the VM, run:"
echo "    ./run_ui.sh"
echo ""
echo "Access the Web UI in your local browser at:"
echo "    http://<YOUR_VM_PUBLIC_IP>:8501"
echo ""
