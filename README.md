
# TriNetra — Satellite-Driven Early Crop Stress & Pest Risk Alert System

Early village-level screening for water stress and pest risk across Mandya district, Karnataka, delivered to smallholder farmers via 2G SMS and automated local-language IVR voice calls.

## System Architecture
```
Sentinel-1 (SAR) + Sentinel-2 (NDVI/NDMI) + CHIRPS Rainfall (Google Earth Engine)
        │
        ▼
7-Year Baseline Z-Score & Crop-Stage Engine (pipeline.py + risk.py)
        │
        ▼
Streamlit Decision Dashboard & What-If Simulator (app.py)
        │
        ▼
2G Basic Phone SMS + Offline IVR Voice Call (Kannada, English, Hindi, Telugu)
        │
        ▼
Crowd-Verified Farmer Reply Loop (Reply 1 / 2) ──► Dynamic Village Risk Update
```
## Target Crop & Pest Rules (`risk.py`)
- **Target Crops:** Paddy & Sugarcane (Mandya irrigated belt)
- **Target Pests:** Early Shoot Borer / Stem Borer & Leaf Folder
- **Water Stress Rule:** Drop in canopy greenness (`NDVI_z <= -1.5`) paired with leaf moisture deficit (`NDMI_z <= -1.2`) or rainfall deficit (`rain_mm_z <= -1.0`).
- **Possible Pest Risk Rule:** Drop in canopy greenness (`NDVI_z <= -1.8`) while leaf moisture remains normal (`NDMI_z > -1.0`) during vulnerable crop growth stages.

## How to Run Locally
1. Install dependencies:
   pip install -r requirements.txt
2. Launch the dashboard:
   streamlit run app.py

## Honest Scope & Limitations
- **Village-Level Screening:** Uses 500 m agricultural buffers around 7 Mandya taluk centers to flag early microclimate risk and prompt field scouting—not a single-plant clinical diagnosis.
- **2G Delivery Prototype:** Uses pre-generated offline `gTTS` IVR voice files (`audio/`) and a simulated 2G phone interface; production deployment connects to a TRAI DLT-registered Exotel/Twilio gateway (~₹0.15/SMS via FPOs and KVKs).
-
