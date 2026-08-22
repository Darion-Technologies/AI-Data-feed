# 🩺 AP NEET UG MBBS & BDS Seat Predictor App

A high-precision, data-driven Streamlit web application for Andhra Pradesh medical & dental admissions, quota allocations, category rankings, and college seat predictions.

---

## 📊 Official Seat Matrix & Data Source

- **Total AP MBBS Seats:** Exactly **7,465 seats** (Verified NMC matrix)
  - **All India Quota (AIQ 15%):** **803 seats**
  - **State Quota Pool (85%):** **6,662 seats**
  - **19 Government Medical Colleges:** **3,415 seats**
  - **20 Private Medical Colleges:** **3,800 seats** (*Cat-A: 1,900, Cat-B: 1,330, Cat-C: 570*)
  - **2 Deemed / Balance Pools:** **250 seats**
- **Total BDS Dental Seats:** **1,440 seats** across 16 colleges (*2 Govt: 160, 14 Private: 1,280*).
- **Official Applicant Pool:** **14,310 verified candidates** with full social category, local area, gender, and EWS attributes.

---

## 🚀 Quick Start

### 1. Run Standalone Locally or on Cloud VM
```bash
cd medical_predictor
./run.sh
```
*Or via Streamlit directly:*
```bash
streamlit run app.py --server.port 8501
```

### 2. Deploy 24/7 Background Service on Linux/Cloud VM
```bash
cd medical_predictor
./deploy.sh
```

---

## 📁 Directory Structure

```
medical_predictor/
├── app.py                     # Standalone Streamlit Web UI
├── data_loader.py             # Data engine & cache loader
├── seat_matrix.py             # 57 AP medical/dental colleges & fee registry
├── reservation_rules.py       # AP statutory reservations & Presidential Order
├── prediction_engine.py       # Deterministic seat confirmation engine
├── visualizations.py          # Interactive Plotly charts
├── data/
│   ├── cleaned_merit_list.parquet   # Bundled 14,310 verified candidate records
│   └── cleaned_merit_list.csv
├── run.sh                     # Standalone launcher
├── deploy.sh                  # Standalone systemd installer
├── medical_predictor.service  # Systemd service unit
├── requirements.txt           # Minimal requirements
└── README.md
```
