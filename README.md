# AI-NTDS — AI-Driven Network Intrusion Detection

Full-stack prototype with a **FastAPI** backend serving a multi-class **LightGBM** model (`BENIGN`, `DoS`, `DDoS`, `PortScan`, `Brute Force`, `Web Attack`), **SHAP** local explanations, SQLite incident storage (`incidents.db`), and a **React + TypeScript + Tailwind** SOC dashboard (with the original Streamlit app retained in `app.py` / `pages/` as a fallback).

> **Data Notice:** If `data/raw/` has no CIC-IDS2017 CSVs, `make data` generates **Synthetic demo data, not real network traffic** (`data_source = "synthetic"`).

## Setup (macOS)

```bash
brew install libomp
make setup
make data
make train
make test
```

## Run Order

- **Terminal 1 (FastAPI backend):**
  ```bash
  make api
  ```
- **Terminal 2 (React frontend):**
  ```bash
  make web
  ```

### URLs
- **React SOC Dashboard:** http://localhost:5173
- **FastAPI Swagger Docs:** http://localhost:8000/docs
- **Fallback Streamlit UI:** `source venv/bin/activate && streamlit run app.py`

## Demo Flow
1. **Overview (`/`):** KPI cards, attack-category bar chart, severity donut, and recent High/Critical incidents.
2. **Detect (`/detect`):** Drag-and-drop CSV upload or click **Use sample data (500 rows)**, sort results, export CSV, and click any row to view its on-demand SHAP explanation drawer.
3. **Simulated Replay (`/replay`):** Replay `demo_flows_unlabeled.csv` in configurable batches with live alert chart and incident feed.
4. **Incidents (`/incidents`):** Filter persisted High/Critical incidents by severity/attack and update incident status.
5. **Model Performance (`/performance`):** Accuracy, macro/weighted F1, benign FPR, latency per 1,000 flows, per-class metrics, and confusion matrix heatmap.

## Limitations
- **Offline / Synthetic Dataset:** Trained on CIC-IDS2017 CSVs or synthetic demo flows when `data/raw/` is empty; no live packet capture.
- **Simulated Burst Factor:** `Fnorm` is a fixed config constant (`burst_factor: "simulated"`) because the dataset has no source IPs (`source_ip`/`destination_ip` are stored as `NULL`).
- **Simulated Replay:** Plays back stored CSV batches on a client-side timer, not live network traffic.
- **Optimistic Random Split & Not Production-Grade:** Stratified random splits share same-distribution traffic between train and test, yielding optimistic metrics compared to unseen-day or production traffic.
