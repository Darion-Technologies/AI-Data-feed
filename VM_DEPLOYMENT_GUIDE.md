# Complete Cloud VM Deployment Guide (Zero Local RAM)

This guide walks you through deploying the **Universal Lossless PDF to Excel/CSV & AI Dataset Studio** onto a remote **Cloud Virtual Machine (VM)**.

> [!TIP]
> **Zero Local RAM**: 100% of PDF processing, OCR rasterization, and dataset transformations execute on the cloud VM. Your local computer uses **0% RAM**, acting solely as a lightweight browser client.

---

## ⚡ Option 1: Automated VM Setup (Native Systemd)

### Step 1: Connect to your Cloud VM
```bash
ssh username@<YOUR_VM_PUBLIC_IP>
```

### Step 2: Clone or Copy this Repository to the VM
```bash
git clone <YOUR_REPO_URL> pdf-converter
cd pdf-converter
```

### Step 3: Run the Automated Setup Script
The `setup_vm.sh` script automatically installs Tesseract OCR, system libraries, configures a 4GB Swap file (protecting low-RAM VMs from OOM), and creates the Python virtual environment:
```bash
./setup_vm.sh
```

### Step 4: Run the Service in the Background
Run the systemd deployment script to keep the app running 24/7 in the background:
```bash
./deploy_service.sh
```

---

## 🐳 Option 2: Docker Container Deployment

If your VM has Docker installed, you can launch the entire studio in one command:

```bash
docker compose up -d --build
```
To check container status:
```bash
docker ps
```

---

## 🌐 Opening Cloud Firewall / Security Groups (Port 8501)

To access the Web UI from your local browser, allow inbound traffic on port `8501`:

### 1. Google Cloud Platform (GCP Compute Engine)
```bash
gcloud compute firewall-rules create allow-pdf-studio \
    --direction=INGRESS \
    --priority=1000 \
    --network=default \
    --action=ALLOW \
    --rules=tcp:8501 \
    --source-ranges=0.0.0.0/0 \
    --target-tags=http-server
```

### 2. AWS EC2
1. In the **AWS EC2 Console**, go to **Security Groups**.
2. Select your VM's Security Group -> **Edit inbound rules**.
3. Add Rule:
   - **Type**: Custom TCP
   - **Port range**: `8501`
   - **Source**: `Anywhere-IPv4` (`0.0.0.0/0`) or `My IP`.

### 3. Microsoft Azure
1. In the **Azure Portal**, navigate to your Virtual Machine -> **Networking**.
2. Click **Add inbound port rule**:
   - **Destination port ranges**: `8501`
   - **Protocol**: `TCP`
   - **Action**: `Allow`

---

## 🔒 Secure Option: Accessing via SSH Tunnel (No Firewall Change Needed)

If you do NOT want to expose port 8501 to the public internet, use an **SSH tunnel** from your local terminal:

```bash
# Run this on your local machine:
ssh -N -L 8501:localhost:8501 username@<YOUR_VM_PUBLIC_IP>
```

Now, open your local browser at:
👉 **`http://localhost:8501`**

All computing and memory remain on the VM, but the connection is encrypted through your private SSH tunnel!

---

## 🛡️ Low-RAM & Memory Safety Features Included

1. **Sequential Page Streaming**: Memory buffers and PyMuPDF pixmaps are explicitly deleted and garbage collected (`gc.collect()`) on every page loop.
2. **4GB Auto-Swap**: `setup_vm.sh` creates a 4GB swap file on the VM root disk so even micro 1GB/2GB RAM VMs will never crash with Out-of-Memory (OOM).
3. **Multi-page Stitching**: Assembles multi-page tables on disk without loading entire uncompressed images into memory.
