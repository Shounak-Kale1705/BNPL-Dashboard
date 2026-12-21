# BNPL Insight Lab

An end-to-end **Buy Now, Pay Later (BNPL)** repayment behaviour analytics and customer risk intelligence platform. It covers the full workflow from raw data cleaning and exploratory analysis to a baseline ML model and an interactive web dashboard.

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Plotly](https://img.shields.io/badge/Plotly-2D%20%26%203D%20Charts-3F4F75)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-black)

---

## Overview

BNPL Insight Lab analyses ~50,000 BNPL transactions to understand repayment outcomes across providers, purchase categories, customer demographics, and credit-score bands.

The repository includes:
- A **full-stack web dashboard** (FastAPI backend + HTML/CSS/Vanilla JS dark Bento UI with interactive Plotly 2D & 3D visuals)
- A **Jupyter notebook** documenting data auditing, cleaning rules, EDA, chi-square / Cramér's V testing, and a baseline Logistic Regression model
- The original **Streamlit dashboard** (`app.py`), preserved independently alongside the full-stack app

---

## Features

- **Overview** — KPI summary cards (total transactions, default rate, late payment rate, paid-on-time rate, total purchase value) and core charts (repayment mix, provider mix, category economics, credit score vs. default rate).
- **Risk Analytics** — Breakdown of repayment risk across providers, categories, and credit-score bands.
- **3D Visualizations** —
  - *Relationship Network*: interactive 3D flow connecting BNPL Provider → Purchase Category → Repayment Outcome with exact connection counts.
  - *Customer Risk Landscape*: 3D scatter plot of age, annual income, and credit score, coloured by repayment outcome and sized by purchase amount (sampled up to 2,500 rows, seed 42).
- **Transaction Explorer** — Live search, sorting, pagination, and full filtered CSV export.
- **Global Filters** — Filter across all views by BNPL provider, purchase category, repayment status, customer age range, and purchase amount range (with Apply / Reset controls).

---

## Dataset Snapshot

| Metric | Value |
|---|---|
| Raw workbook (`data/bnpl_unclean_uneven.xlsx`) | 50,050 rows |
| Cleaned dataset (`data/cleaned_bnpl.csv`) | 49,756 rows |
| Default view (`Purchase_Amount` in `[0, $7,087]`, 99th pct.) | 49,258 rows |
| Paid On Time / Late Payment / Defaulted | 75.23% / 16.00% / 8.76% |
| Total Purchase Value (default view) | \$32,783,506 |

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend API** | FastAPI, Pydantic, Pandas, NumPy, Plotly, Uvicorn |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Plotly.js |
| **Data & ML Notebook** | Jupyter, SciPy, scikit-learn, Matplotlib, Seaborn, NetworkX, OpenPyXL |
| **Legacy Dashboard** | Streamlit (`app.py`) |
| **Deployment** | Vercel (single-project Python serverless + static frontend) |

---

## Project Structure

```text
BNPL-Dashboard/
├── api/
│   └── index.py               # FastAPI entrypoint (local Uvicorn & Vercel)
├── backend/
│   ├── config.py              # Paths, palette, constants & env config
│   ├── data_loader.py         # Cached CSV loader & schema validation
│   ├── analytics.py           # Filtering, KPIs, aggregations & pagination
│   └── visualizations.py      # Plotly 2D & 3D figure builders
├── frontend/
│   ├── index.html             # Bento dashboard UI shell
│   ├── css/                   # Theme variables, layout, components & responsive styles
│   ├── js/                    # API client, charts, filters, table & view logic
│   └── assets/icons/          # Favicon
├── data/
│   ├── bnpl_unclean_uneven.xlsx   # Raw dataset
│   └── cleaned_bnpl.csv           # Cleaned dataset used by the apps
├── notebooks/
│   └── BNPL_Insight_Lab.ipynb # Cleaning, EDA, stats & baseline ML model
├── tests/
│   └── test_parity_and_api.py # API & analytical parity checks
├── app.py                     # Original Streamlit dashboard (preserved)
├── pyproject.toml             # Lean API dependencies (used by Vercel)
├── requirements-api.txt       # Local FastAPI dependencies
├── requirements.txt           # Streamlit & notebook dependencies
├── vercel.json                # Vercel deployment config
├── DEPLOYMENT.md              # Step-by-step Vercel deployment guide
└── PRESENTATION_GUIDE.md      # Project walkthrough & interview Q&A notes
```

---

## Quick Start

### 1. Run the Full-Stack Dashboard (FastAPI + Frontend)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-api.txt
uvicorn api.index:app --reload --port 8000
```

- App: http://localhost:8000
- Interactive API docs (Swagger): http://localhost:8000/docs

### 2. Run the Original Streamlit Dashboard (Optional)

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

- App: http://localhost:8501

### 3. Run API & Parity Tests

```powershell
python tests/test_parity_and_api.py
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | API status, version, and dataset availability |
| `GET` | `/api/filters` | Available filter options and default bounds |
| `GET` | `/api/dashboard/overview` | Default-view KPIs and dataset metadata |
| `POST` | `/api/dashboard/filter` | Synchronized KPIs, charts, 3D visuals, and paginated rows |
| `POST` | `/api/charts/relationship-network` | 3D relationship network figure and edge count tables |
| `POST` | `/api/charts/customer-risk` | 3D customer risk scatter plot (sampled) |
| `POST` | `/api/transactions` | Filtered, searchable, sortable, paginated records |
| `POST` | `/api/export/csv` | Streamed CSV download of filtered transactions |

---

## Deployment

The full-stack app is configured for single-project deployment on **Vercel** (`vercel.json` + `pyproject.toml`). See [DEPLOYMENT.md](./DEPLOYMENT.md) for step-by-step instructions.

---

## Notes & Limitations

- This is an **educational analytics project**, not a production credit-risk or lending decision system.
- Visual patterns and statistical associations (e.g., chi-square, Cramér's V) do not imply causation.
- The notebook's baseline Logistic Regression model achieved **accuracy ≈ 0.553** and **macro F1 ≈ 0.392** (default precision ≈ 0.16, recall ≈ 0.58) — useful as a learning baseline, not for operational use.
- See [PRESENTATION_GUIDE.md](./PRESENTATION_GUIDE.md) for a concise walkthrough and design trade-offs.
