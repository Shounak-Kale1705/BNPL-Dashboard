# BNPL Insight Lab

An end-to-end BNPL repayment analytics portfolio project built with Python, Pandas, SciPy, scikit-learn and Streamlit.

## What is included
- `notebooks/BNPL_Insight_Lab.ipynb` — beginner-friendly, step-by-step notebook: data audit, cleaning, EDA, hypothesis testing, baseline multiclass classification and CSV export.
- `app.py` — interactive Streamlit dashboard with sidebar filters, KPI cards, repayment/provider/category charts, a 3D relationship network and a 3D customer risk landscape.
- `data/bnpl_unclean_uneven.xlsx` — supplied raw workbook.
- `data/cleaned_bnpl.csv` — cleaned data ready for the dashboard.
- `requirements.txt` — dependencies.

## Run locally (Windows PowerShell)
```powershell
cd BNPL_Insight_Lab
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
Open the local URL shown by Streamlit (normally http://localhost:8501).

## Run the notebook
```powershell
jupyter notebook
```
Open `notebooks/BNPL_Insight_Lab.ipynb`. The raw Excel file is in `data/`, and the notebook reads it using `../data/bnpl_unclean_uneven.xlsx`. Run all cells from top to bottom. The final cell exports `data/cleaned_bnpl.csv`.

## Dashboard features
1. Global filters: provider, category, repayment outcome, age and purchase amount.
2. KPIs: transaction count, default rate, late-payment rate, on-time rate and total purchase value.
3. Provider repayment mix and category economics.
4. 3D relationship network: provider → purchase category → repayment outcome. Edges represent observed transaction counts.
5. 3D customer landscape: age, income and credit score, coloured by repayment outcome.
6. Filtered transaction table and CSV download.

## Important analytical notes
- The source workbook contains 50,050 rows. Cleaning removes exact duplicate rows, fills missing age/income with medians, removes rows missing the target or category, and removes implausible numeric values using the rules documented in the notebook.
- The 3D network shows co-occurrence/transaction volume, not causality.
- The model is a baseline Logistic Regression classifier. Review macro F1 and per-class precision/recall, especially for the minority `Defaulted` class. Do not report a model score until you run the notebook.
- This is an observational educational project, not a real credit-risk decision system. Avoid causal claims or using predictions to approve/decline real customers.

## Suggested resume title
**BNPL Insight Lab — Repayment Behaviour Analytics & Interactive Risk Intelligence Dashboard**

Suggested resume bullet (add measured metrics only after running the notebook):
- Built an end-to-end BNPL analytics solution on 50K+ transactions, performing data quality remediation, exploratory analysis, statistical hypothesis testing and multiclass baseline modelling; developed a Streamlit dashboard with interactive filters, a 3D customer risk landscape and a 3D provider-category-outcome relationship network.

## Results from the supplied dataset (reproducible notebook run)
- Source rows: 50,050; cleaned rows: 49,756.
- Repayment mix: 75.3% paid on time, 16.0% late, 8.8% defaulted.
- Provider vs repayment: chi-square p ≈ 0.683, Cramer's V ≈ 0.006 in this cleaned sample; this analysis does not show a meaningful association.
- Credit-score band vs repayment: chi-square p < 0.001, Cramer's V ≈ 0.206; an association exists, but it is not proof of causation.
- Baseline Logistic Regression: accuracy ≈ 0.553, macro F1 ≈ 0.392. Default-class precision ≈ 0.16 and recall ≈ 0.58, so many non-default transactions are flagged as default. This is not suitable for operational decisions.
