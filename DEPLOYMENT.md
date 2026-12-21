# Deployment Guide — Vercel Only (BNPL Insight Lab)

This guide walks through deploying both the **HTML/CSS/Vanilla JS frontend** and the **Python FastAPI backend** as a **single Vercel project** under one domain. No Render, Railway, Netlify, or external backend hosting is required.

---

## Architecture Summary on Vercel

| Layer | Location | How Vercel Serves It |
|---|---|---|
| FastAPI Serverless Backend | `api/index.py` (imports `backend/`) | Vercel Python Runtime (Fluid Compute) |
| Static Frontend | `frontend/` (`index.html`, `css/`, `js/`, `assets/`) | Mounted by FastAPI via `StaticFiles` (eligible for Vercel CDN promotion) and routed via `vercel.json` |
| Dataset | `data/cleaned_bnpl.csv` | Bundled into the Python function via `includeFiles` in `vercel.json` |
| Python Dependencies | `pyproject.toml` (takes precedence over `requirements.txt` on Vercel) | Installs only lean API deps (`fastapi`, `pydantic`, `pandas`, `numpy`, `plotly`, `uvicorn`) so the bundle stays well under Vercel's 500 MB Python limit |

> `requirements.txt`, `app.py`, `notebooks/BNPL_Insight_Lab.ipynb`, and `.devcontainer/` are preserved untouched so the original Streamlit app continues working independently.

---

## Step-by-Step Deployment

### 1. Push the Feature Branch to GitHub (after review & approval)

```powershell
git status
git branch
git add -A
git commit -m "feat: migrate BNPL Insight Lab to FastAPI + HTML/CSS/JS for Vercel"
git push -u origin feature/fastapi-frontend-migration
```

### 2. Open Vercel

Go to https://vercel.com and sign in with your GitHub account.

### 3. Import the GitHub Repository

1. Click **Add New… → Project**.
2. Select `Shounak-Kale1705/BNPL-Dashboard`.
3. Click **Import**.

### 4. Configure Project Root and Build Settings

- **Framework Preset**: Auto-detected as **FastAPI** (or leave default).
- **Root Directory**: `./` (repository root).
- **Build Command**: Leave empty (no JS bundler needed).
- **Output Directory**: Leave empty (static assets are mounted from `frontend/` and routed via `vercel.json`).
- **Install Command**: Leave default (Vercel uses `uv` with `pyproject.toml`).

### 5. Configure Python Runtime Requirements

- `.python-version` pins Python `3.12`.
- `pyproject.toml` defines `requires-python = ">=3.12"` and lean runtime dependencies only (omitting `streamlit`, `jupyter`, `matplotlib`, `seaborn`, `scikit-learn`, `scipy`, and `openpyxl` from the serverless bundle).
- `vercel.json` explicitly includes `data/cleaned_bnpl.csv`, `backend/**`, and `frontend/**`, and excludes `data/bnpl_unclean_uneven.xlsx`, `notebooks/**`, `tests/**`, `.venv/**`, and `app.py`.

### 6. Configure Environment Variables (Optional)

No secrets or database credentials are required. Optional variables you can set under **Project Settings → Environment Variables**:

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `production` | Environment label returned by `/api/health` |
| `BNPL_DATA_PATH` | *(auto-resolved)* | Optional override path to `cleaned_bnpl.csv` |
| `CORS_ORIGINS` | *(empty — same-origin)* | Comma-separated origins if calling the API from another domain |

### 7. Deploy the Application

Click **Deploy**. Vercel will install dependencies from `pyproject.toml`, package `api/index.py` with `data/cleaned_bnpl.csv`, and assign a preview/production URL (e.g., `https://<your-project>.vercel.app`).

### 8. Test the Deployed Frontend

Open your Vercel URL in a browser and confirm:
- **BNPL INSIGHT LAB** header loads with live dataset status chip (`49,756 records · API online`).
- All 5 KPI cards render values immediately.
- **Overview** charts render (Repayment Mix, Provider Repayment Mix, Category Economics, Credit Score & Default Rate).
- **3D Relationship Network** renders interactively (rotate, zoom, hover edge counts) and the connection counts expander opens.
- **Customer Risk Landscape** renders interactively with sampled points.
- **Explore Data** table searches, sorts, paginates, and **Download CSV** downloads filtered rows.
- Sidebar filters and **Reset All** update every section consistently.

### 9. Test the FastAPI Endpoints

Replace `<url>` with your deployed Vercel domain:

```powershell
curl https://<url>/api/health
curl https://<url>/api/filters
curl https://<url>/api/dashboard/overview
curl -X POST https://<url>/api/dashboard/filter -H "Content-Type: application/json" -d "{}"
curl -X POST https://<url>/api/charts/relationship-network -H "Content-Type: application/json" -d "{}"
curl -X POST https://<url>/api/charts/customer-risk -H "Content-Type: application/json" -d "{}"
curl -X POST https://<url>/api/transactions -H "Content-Type: application/json" -d "{\"page\":1,\"page_size\":10}"
```

Confirm each returns HTTP `200` with live dataset JSON and no CORS errors.

### 10. Verify Frontend ↔ Backend Communication

Open Browser DevTools → **Network** tab on your Vercel URL, toggle a filter (e.g., select only `Klarna`), and verify:
- `POST /api/dashboard/filter` returns `200` on the same origin (`https://<url>/api/dashboard/filter`).
- KPI cards, all charts, 3D visuals, and the table all update to match `Klarna` only.
- Browser Console shows zero uncaught JavaScript errors.

---

## Redeploying on New Commits

Once connected to GitHub:
- **Feature branch pushes** (like `feature/fastapi-frontend-migration`) automatically trigger a **Preview Deployment** on Vercel.
- **Merging to `main`** (after your review) automatically triggers a **Production Deployment**.
- Manual redeploy: Vercel Dashboard → **Deployments → ⋮ → Redeploy**.

---

## Troubleshooting

- **Function returns `503 Dataset not found`**: Verify `data/cleaned_bnpl.csv` is committed to Git and included in `vercel.json` `functions["api/index.py"].includeFiles`.
- **Bundle exceeds 500 MB**: Confirm `pyproject.toml` is present at repo root (so Vercel installs only lean API deps, not `requirements.txt`).
- **Response exceeds 4.5 MB (`413`)**: CSV exports already use `StreamingResponse`, which bypasses the 4.5 MB buffered body cap. Dashboard filter JSON responses are compact (under 1 MB for default views).
- **Local preview with Vercel CLI**:
  ```powershell
  npm i -g vercel
  vercel dev
  ```
