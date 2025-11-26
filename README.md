# StreetFixx

StreetFix is a lightweight tool for managing road reports in the Philippines. You can run it fully offline via the command-line helper or launch the optional Streamlit dashboard when you want a UI. Both paths let you log new issues, analyze regional trends, and quickly triage photos with built-in image processing.

## Features
- Capture road reports with severity, status, and geolocated Philippine areas.
- Visualize analytics per region (status counts, severity trends, and timelines).
- Map every report and filter views by region.
- Image processing lab that highlights surface stress and estimates severity.

## Getting started (standalone CLI)
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Explore the CLI:
   ```bash
   python -m streetfix.cli --help
   ```
3. Add a report (example):
   ```bash
   python -m streetfix.cli add "Quezon City" "Metro Manila" "NCR" "Pothole" 4 "Open" 14.676 121.0437 "Pothole near EDSA corner"
   ```
4. View analytics per region:
   ```bash
   python -m streetfix.cli analytics --region NCR
   ```
5. Run an image analysis and save the annotated preview:
   ```bash
   python -m streetfix.cli analyze-image road.jpg --output heatmap.png
   ```

## Optional Streamlit dashboard
If you prefer a UI and have Streamlit installed, you can still launch the dashboard:
```bash
streamlit run streamlit_app.py
```

## Data
Initial seed data lives in `data/reports.csv` and focuses on key cities across the Philippines. Submitting a report through the app appends to this file so analytics stay in sync.
