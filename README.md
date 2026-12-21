# BNPL Insight Lab

An end-to-end Buy Now, Pay Later (BNPL) repayment behaviour analytics and customer risk intelligence platform built with Python, Pandas, NumPy, SciPy, scikit-learn, Plotly, **FastAPI**, and a modern **HTML5/CSS3/Vanilla JS** frontend — while preserving the original **Streamlit** dashboard (`app.py`) independently.

## Architecture

```text
BNPL-Dashboard/
├── api/
│   └── index.py               # FastAPI entrypoint (Vercel serverless + local Uvicorn)
├── backend/
│   ├── __init__.py
│   ├── config.py              # Paths, palette, constants, env config
│   ├── data_loader.py         # Cached CSV loader & schema validation
│   ├── analytics.py           # Exact filtering, KPIs, aggregations, pagination
│   └── visualizations.py      # Plotly 2D & 3D figure JSON builders
├── frontend/
│   ├── index.html             # Semantic HTML5 Bento dashboard shell
│   ├── css/
│   │   ├── variables.css      # Dark charcoal + mint/lime design tokens
│   │   ├── layout.css         # Top nav, asymmetrical Bento grid & filter drawer
│   │   ├── components.css     # Cards, KPIs, heatmap, progress bars & tables
│   │   └── responsive.css     # Desktop, tablet & mobile breakpoints
│   ├── js/
│   │   ├── api.js             # Centralized Fetch API client (relative URLs)
│   │   ├── dashboard.js       # View orchestration & Bento insight renderers
│   │   ├── charts.js          # Unified Plotly.js Bento theme & chart renderers
│   │   ├── filters.js         # Staged drawer filters (Apply / Reset)
│   │   └── table.js           # Transaction Explorer search/sort/paging/CSV
│   └── assets/
│       └── icons/favicon.svg
├── data/
│   ├── bnpl_unclean_uneven.xlsx   # Supplied raw workbook (50,050 rows)
│   └── cleaned_bnpl.csv           # Cleaned dataset (49,756 rows)
├── notebooks/
│   └── BNPL_Insight_Lab.ipynb     # Data audit, cleaning, EDA, stats & ML baseline
├── tests/
│   └── test_parity_and_api.py     # API & analytical parity test suite
├── app.py                     # Original Streamlit dashboard (preserved)
├── requirements.txt           # Original Streamlit & notebook dependencies (preserved)
├── requirements-api.txt       # Lean FastAPI backend dependencies (local convenience)
├── pyproject.toml             # Lean PEP 621 dependencies prioritized by Vercel
├── .python-version            # Python 3.12 pin for Vercel
├── vercel.json                # Single-project Vercel deployment config
└── DEPLOYMENT.md              # Step-by-step Vercel-only deployment guide
```

## Run the New Full-Stack App Locally (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-api.txt
uvicorn api.index:app --reload --port 8000
```

Open http://localhost:8000 in your browser. Interactive OpenAPI docs are available at http://localhost:8000/docs.

## Run the Original Streamlit Dashboard (Preserved)

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit (normally http://localhost:8501).

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | API status, app metadata, and dataset availability |
| `GET` | `/api/filters` | Available filter options & default bounds |
| `GET` | `/api/dashboard/overview` | Five KPIs for default filter view + dataset metadata |
| `POST` | `/api/dashboard/filter` | Synchronized KPIs, overview charts, 3D charts, network tables & paginated rows |
| `POST` | `/api/charts/relationship-network` | 3D Provider → Category → Repayment Outcome figure & exact count tables |
| `POST` | `/api/charts/customer-risk` | 3D Customer Risk Landscape scatter plot (sampled up to 2,500 rows, seed 42) |
| `POST` | `/api/transactions` | Filtered, searchable, sortable, paginated transaction records |
| `POST` | `/api/export/csv` | Streamed CSV download of all matching filtered transactions |

## Deploy on Vercel (Single Project)

See [DEPLOYMENT.md](./DEPLOYMENT.md) for the complete step-by-step Vercel-only deployment guide.

## Analytical Parity & Features

1. **Five Global Filters**: BNPL Provider, Purchase Category, Repayment Outcome, Customer Age range, and Purchase Amount range (default cap at the 99th percentile `$7,087`, matching `app.py`).
2. **Five KPIs**: Total Transactions, Default Rate, Late Payment Rate, Paid on Time Rate, and Total Purchase Value.
3. **Overview Visualizations**: Repayment Mix donut, Provider Repayment Mix stacked bar, Purchase Category Economics horizontal bar, and Credit Score & Default Rate line curve.
4. **3D Relationship Network**: Provider → Purchase Category → Repayment Outcome with interactive hover counts and exact connection count tables.
5. **3D Customer Risk Landscape**: Customer Age, Annual Income, Credit Score, colored by Repayment Outcome, sized by Purchase Amount.
6. **Explore Data**: Live search, sortable columns, pagination, and full filtered CSV export.

## Analytical Notes

- Source workbook: 50,050 rows; cleaned dataset (`data/cleaned_bnpl.csv`): 49,756 rows.
- Default Streamlit filter view (`Purchase_Amount` in `[0, 7087]`): 49,258 rows (75.23% paid on time, 16.00% late, 8.76% defaulted, `$32,783,506` total purchase value).
- This is an observational educational analytics project, not a real credit-risk decision system. Patterns shown do not establish causation.
- Notebook baseline Logistic Regression results (from original run): accuracy ≈ 0.553, macro F1 ≈ 0.392 (default precision ≈ 0.16, recall ≈ 0.58). Not suitable for operational lending decisions.
