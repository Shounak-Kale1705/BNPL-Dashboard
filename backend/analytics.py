"""Core analytical logic matching app.py with exact parity."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .config import (
    CREDIT_EDGES,
    CREDIT_LABELS,
    DEFAULT_PAGE_SIZE,
    EXPLORER_COLUMNS,
    MAX_PAGE_SIZE,
    STATUS_ORDER,
)
from .data_loader import load_dataset


def get_filter_options(df_all: pd.DataFrame | None = None) -> dict[str, Any]:
    """Return available filter values and default bounds matching app.py."""
    data = df_all if df_all is not None else load_dataset()

    providers = sorted(data["BNPL_Provider"].dropna().unique().tolist())
    categories = sorted(data["Purchase_Category"].dropna().unique().tolist())
    statuses = list(STATUS_ORDER)

    age_min = int(data["Customer_Age"].min())
    age_max = int(data["Customer_Age"].max())
    amount_q99 = max(int(data["Purchase_Amount"].quantile(0.99)), 1)
    amount_abs_max = int(data["Purchase_Amount"].max())

    return {
        "providers": providers,
        "categories": categories,
        "statuses": statuses,
        "customer_age": {
            "min": age_min,
            "max": age_max,
            "default_min": age_min,
            "default_max": age_max,
        },
        "purchase_amount": {
            "min": 0,
            "max": amount_q99,
            "absolute_max": amount_abs_max,
            "default_min": 0,
            "default_max": amount_q99,
        },
        "total_dataset_rows": int(len(data)),
    }


def apply_filters(
    df_all: pd.DataFrame,
    providers: list[str] | None = None,
    categories: list[str] | None = None,
    statuses: list[str] | None = None,
    age_min: int | None = None,
    age_max: int | None = None,
    amount_min: float | None = None,
    amount_max: float | None = None,
) -> pd.DataFrame:
    """Apply the exact five global filters from app.py.

    Unspecified (None) parameters default to the exact initial Streamlit filter
    settings: all providers, all categories, all statuses, full age range, and
    purchase amount between 0 and int(quantile(0.99)).
    Explicit empty lists ([]) correctly yield zero matching rows.
    """
    default_providers = sorted(df_all["BNPL_Provider"].dropna().unique().tolist())
    default_categories = sorted(df_all["Purchase_Category"].dropna().unique().tolist())
    default_statuses = list(STATUS_ORDER)
    default_age_min = int(df_all["Customer_Age"].min())
    default_age_max = int(df_all["Customer_Age"].max())
    default_amount_max = max(int(df_all["Purchase_Amount"].quantile(0.99)), 1)

    sel_providers = default_providers if providers is None else providers
    sel_categories = default_categories if categories is None else categories
    sel_statuses = default_statuses if statuses is None else statuses
    sel_age_min = default_age_min if age_min is None else age_min
    sel_age_max = default_age_max if age_max is None else age_max
    sel_amount_min = 0 if amount_min is None else amount_min
    sel_amount_max = default_amount_max if amount_max is None else amount_max

    mask = (
        df_all["BNPL_Provider"].isin(sel_providers)
        & df_all["Purchase_Category"].isin(sel_categories)
        & df_all["Repayment_Status"].isin(sel_statuses)
        & df_all["Customer_Age"].between(sel_age_min, sel_age_max)
        & df_all["Purchase_Amount"].between(sel_amount_min, sel_amount_max)
    )
    return df_all[mask].copy()


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute the exact five KPIs defined in app.py."""
    total = int(len(df))
    if total == 0:
        return {
            "total_transactions": 0,
            "default_rate": 0.0,
            "late_payment_rate": 0.0,
            "paid_on_time_rate": 0.0,
            "total_purchase_value": 0.0,
        }

    default_rate = float((df["Repayment_Status"] == "Defaulted").mean() * 100)
    late_rate = float((df["Repayment_Status"] == "Late Payment").mean() * 100)
    on_time_rate = float((df["Repayment_Status"] == "Paid On Time").mean() * 100)
    spend = float(df["Purchase_Amount"].sum())

    return {
        "total_transactions": total,
        "default_rate": default_rate,
        "late_payment_rate": late_rate,
        "paid_on_time_rate": on_time_rate,
        "total_purchase_value": spend,
    }


def compute_repayment_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Repayment outcome counts matching app.py Overview chart 1."""
    counts = df["Repayment_Status"].value_counts().reindex(STATUS_ORDER).fillna(0).reset_index()
    counts.columns = ["Repayment outcome", "Transactions"]
    return counts


def compute_provider_mix(df: pd.DataFrame) -> pd.DataFrame:
    """Provider repayment mix (%) matching app.py Overview chart 2."""
    mix = pd.crosstab(df["BNPL_Provider"], df["Repayment_Status"], normalize="index") * 100
    mix = (
        mix.reindex(columns=STATUS_ORDER, fill_value=0)
        .reset_index()
        .melt(id_vars="BNPL_Provider", var_name="Outcome", value_name="Share")
    )
    return mix


def compute_category_economics(df: pd.DataFrame) -> pd.DataFrame:
    """Category total spend & count matching app.py Overview chart 3."""
    return (
        df.groupby("Purchase_Category", as_index=False)
        .agg(
            Transactions=("Transaction_ID", "count"),
            Total_Spend=("Purchase_Amount", "sum"),
        )
        .sort_values("Total_Spend", ascending=True)
    )


def compute_credit_default_curve(df: pd.DataFrame) -> pd.DataFrame:
    """Default rate by credit-score band matching app.py Overview chart 4."""
    work = df.copy()
    work["Credit_Band"] = pd.cut(
        work["Credit_Score"],
        bins=CREDIT_EDGES,
        labels=CREDIT_LABELS,
        include_lowest=True,
    )
    return (
        work.assign(Default=(work["Repayment_Status"] == "Defaulted").astype(int))
        .groupby("Credit_Band", observed=False)["Default"]
        .mean()
        .mul(100)
        .reset_index(name="Default rate")
    )


def compute_network_tables(df: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    """Exact Provider→Category and Category→Outcome counts matching app.py."""
    provider_category = (
        df.groupby(["BNPL_Provider", "Purchase_Category"])
        .size()
        .reset_index(name="transactions")
        .sort_values("transactions", ascending=False)
    )
    category_outcome = (
        df.groupby(["Purchase_Category", "Repayment_Status"])
        .size()
        .reset_index(name="transactions")
        .sort_values("transactions", ascending=False)
    )
    return {
        "provider_category": provider_category.to_dict(orient="records"),
        "category_outcome": category_outcome.to_dict(orient="records"),
    }


def query_transactions(
    df: pd.DataFrame,
    search: str | None = None,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_by: str | None = None,
    sort_dir: str = "asc",
) -> dict[str, Any]:
    """Filter, search, sort, and paginate transaction records."""
    safe_page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    safe_page = max(1, page)

    available_cols = [c for c in EXPLORER_COLUMNS if c in df.columns]
    result_df = df[available_cols]

    if search and search.strip():
        needle = search.strip().lower()
        mask = pd.Series(False, index=result_df.index)
        for col in available_cols:
            mask |= result_df[col].astype(str).str.lower().str.contains(needle, regex=False)
        result_df = result_df[mask]

    if sort_by and sort_by in available_cols:
        ascending = sort_dir.lower() != "desc"
        result_df = result_df.sort_values(by=sort_by, ascending=ascending, kind="mergesort")

    total_rows = int(len(result_df))
    total_pages = max(1, (total_rows + safe_page_size - 1) // safe_page_size)
    if safe_page > total_pages:
        safe_page = total_pages

    start = (safe_page - 1) * safe_page_size
    end = start + safe_page_size
    page_df = result_df.iloc[start:end]

    records: list[dict[str, Any]] = []
    for row in page_df.to_dict(orient="records"):
        records.append(
            {
                "Transaction_ID": str(row.get("Transaction_ID", "")),
                "Customer_Age": int(row["Customer_Age"]),
                "Gender": str(row.get("Gender", "")),
                "Annual_Income": float(row["Annual_Income"]),
                "Credit_Score": int(row["Credit_Score"]),
                "Purchase_Category": str(row.get("Purchase_Category", "")),
                "BNPL_Provider": str(row.get("BNPL_Provider", "")),
                "Purchase_Amount": float(row["Purchase_Amount"]),
                "Repayment_Status": str(row.get("Repayment_Status", "")),
            }
        )

    return {
        "columns": available_cols,
        "rows": records,
        "pagination": {
            "page": safe_page,
            "page_size": safe_page_size,
            "total_rows": total_rows,
            "total_pages": total_pages,
        },
    }


def _build_stacked_series(df: pd.DataFrame, group_col: str, ordered_labels: list[str] | None = None) -> list[dict[str, Any]]:
    """Aggregate repayment outcome counts & default rate for a grouping dimension."""
    counts = pd.crosstab(df[group_col], df["Repayment_Status"]).reindex(columns=STATUS_ORDER, fill_value=0)
    if ordered_labels is not None:
        counts = counts.reindex(ordered_labels, fill_value=0)
    series: list[dict[str, Any]] = []
    for label, row in counts.iterrows():
        paid = int(row["Paid On Time"])
        late = int(row["Late Payment"])
        defaulted = int(row["Defaulted"])
        total = paid + late + defaulted
        default_rate = (defaulted / total * 100.0) if total > 0 else 0.0
        series.append(
            {
                "label": str(label),
                "paid_on_time": paid,
                "late_payment": late,
                "defaulted": defaulted,
                "total": total,
                "default_rate": default_rate,
            }
        )
    return series


def compute_bento_insights(df: pd.DataFrame) -> dict[str, Any]:
    """Compute additive Bento UI insights directly from the filtered dataset."""
    if df.empty:
        return {
            "repayment_series": {
                "by_provider": [],
                "by_category": [],
                "by_credit_band": [],
            },
            "provider_rankings": [],
            "category_breakdown": [],
            "heatmaps": {
                "provider_category": {"x_labels": [], "y_labels": [], "z_values": [], "z_counts": []},
                "category_outcome": {"x_labels": [], "y_labels": [], "z_values": [], "z_counts": []},
                "credit_outcome": {"x_labels": [], "y_labels": [], "z_values": [], "z_counts": []},
            },
            "credit_curve": [],
            "intelligence": {
                "headline": "No transactions match the current filter selection.",
                "detail": "Reset or widen your filters to generate BNPL insights.",
                "highest_default_provider": None,
                "highest_on_time_provider": None,
                "top_spend_category": None,
                "highest_risk_band": None,
            },
        }

    work = df.copy()
    work["Credit_Band"] = pd.cut(
        work["Credit_Score"],
        bins=CREDIT_EDGES,
        labels=CREDIT_LABELS,
        include_lowest=True,
    )
    work["Is_Default"] = (work["Repayment_Status"] == "Defaulted").astype(int)
    work["Is_Late"] = (work["Repayment_Status"] == "Late Payment").astype(int)
    work["Is_OnTime"] = (work["Repayment_Status"] == "Paid On Time").astype(int)

    # Stacked series for REPAYMENT ANALYTICS toggle (By Provider / By Category / By Credit Band)
    providers_sorted = sorted(work["BNPL_Provider"].dropna().unique().tolist())
    categories_sorted = sorted(work["Purchase_Category"].dropna().unique().tolist())
    repayment_series = {
        "by_provider": _build_stacked_series(work, "BNPL_Provider", providers_sorted),
        "by_category": _build_stacked_series(work, "Purchase_Category", categories_sorted),
        "by_credit_band": _build_stacked_series(work, "Credit_Band", CREDIT_LABELS),
    }

    # Provider performance rankings
    prov_agg = (
        work.groupby("BNPL_Provider", as_index=False)
        .agg(
            transactions=("Transaction_ID", "count"),
            total_spend=("Purchase_Amount", "sum"),
            on_time_rate=("Is_OnTime", "mean"),
            late_rate=("Is_Late", "mean"),
            default_rate=("Is_Default", "mean"),
        )
        .sort_values("transactions", ascending=False)
    )
    provider_rankings = [
        {
            "provider": str(row["BNPL_Provider"]),
            "transactions": int(row["transactions"]),
            "total_spend": float(row["total_spend"]),
            "on_time_rate": float(row["on_time_rate"] * 100.0),
            "late_rate": float(row["late_rate"] * 100.0),
            "default_rate": float(row["default_rate"] * 100.0),
        }
        for _, row in prov_agg.iterrows()
    ]

    # Category economics breakdown (for Spend / Volume switcher)
    cat_agg = (
        work.groupby("Purchase_Category", as_index=False)
        .agg(
            transactions=("Transaction_ID", "count"),
            total_spend=("Purchase_Amount", "sum"),
            default_rate=("Is_Default", "mean"),
        )
        .sort_values("total_spend", ascending=True)
    )
    category_breakdown = [
        {
            "category": str(row["Purchase_Category"]),
            "transactions": int(row["transactions"]),
            "total_spend": float(row["total_spend"]),
            "default_rate": float(row["default_rate"] * 100.0),
        }
        for _, row in cat_agg.iterrows()
    ]

    # Heatmap 1: Provider × Category (default rate %)
    pc_rate = (
        work.pivot_table(
            index="BNPL_Provider",
            columns="Purchase_Category",
            values="Is_Default",
            aggfunc="mean",
        )
        .reindex(index=providers_sorted, columns=categories_sorted)
        .mul(100.0)
    )
    pc_count = (
        work.pivot_table(
            index="BNPL_Provider",
            columns="Purchase_Category",
            values="Transaction_ID",
            aggfunc="count",
            fill_value=0,
        )
        .reindex(index=providers_sorted, columns=categories_sorted, fill_value=0)
    )
    provider_category_hm = {
        "x_labels": categories_sorted,
        "y_labels": providers_sorted,
        "z_values": [
            [None if pd.isna(pc_rate.loc[p, c]) else round(float(pc_rate.loc[p, c]), 2) for c in categories_sorted]
            for p in providers_sorted
        ],
        "z_counts": [
            [int(pc_count.loc[p, c]) for c in categories_sorted]
            for p in providers_sorted
        ],
        "x_title": "Purchase Category",
        "y_title": "BNPL Provider",
        "value_suffix": "%",
        "value_label": "Default Rate",
    }

    # Heatmap 2: Category × Repayment Outcome (share % within category)
    co_counts = (
        pd.crosstab(work["Purchase_Category"], work["Repayment_Status"])
        .reindex(index=categories_sorted, columns=STATUS_ORDER, fill_value=0)
    )
    co_share = (
        pd.crosstab(work["Purchase_Category"], work["Repayment_Status"], normalize="index")
        .reindex(index=categories_sorted, columns=STATUS_ORDER, fill_value=0)
        .mul(100.0)
    )
    category_outcome_hm = {
        "x_labels": STATUS_ORDER,
        "y_labels": categories_sorted,
        "z_values": [
            [round(float(co_share.loc[c, s]), 2) for s in STATUS_ORDER]
            for c in categories_sorted
        ],
        "z_counts": [
            [int(co_counts.loc[c, s]) for s in STATUS_ORDER]
            for c in categories_sorted
        ],
        "x_title": "Repayment Outcome",
        "y_title": "Purchase Category",
        "value_suffix": "%",
        "value_label": "Outcome Share",
    }

    # Heatmap 3: Credit Band × Repayment Outcome (share % within credit band)
    cb_counts = (
        pd.crosstab(work["Credit_Band"], work["Repayment_Status"])
        .reindex(index=CREDIT_LABELS, columns=STATUS_ORDER, fill_value=0)
    )
    cb_totals = cb_counts.sum(axis=1)
    credit_outcome_hm = {
        "x_labels": STATUS_ORDER,
        "y_labels": CREDIT_LABELS,
        "z_values": [
            [
                None if int(cb_totals.loc[b]) == 0 else round(float(cb_counts.loc[b, s] / cb_totals.loc[b] * 100.0), 2)
                for s in STATUS_ORDER
            ]
            for b in CREDIT_LABELS
        ],
        "z_counts": [
            [int(cb_counts.loc[b, s]) for s in STATUS_ORDER]
            for b in CREDIT_LABELS
        ],
        "x_title": "Repayment Outcome",
        "y_title": "Credit Score Band",
        "value_suffix": "%",
        "value_label": "Band Share",
    }

    # Credit score default curve
    credit_grp = (
        work.groupby("Credit_Band", observed=False)
        .agg(default_rate=("Is_Default", "mean"), transactions=("Transaction_ID", "count"))
        .reindex(CREDIT_LABELS)
    )
    credit_curve = [
        {
            "band": str(b),
            "default_rate": None if pd.isna(credit_grp.loc[b, "default_rate"]) else float(credit_grp.loc[b, "default_rate"] * 100.0),
            "transactions": int(credit_grp.loc[b, "transactions"]),
        }
        for b in CREDIT_LABELS
    ]

    # Deterministic BNPL Intelligence summary (zero AI fabrication)
    highest_default_prov = max(provider_rankings, key=lambda r: r["default_rate"])
    highest_on_time_prov = max(provider_rankings, key=lambda r: r["on_time_rate"])
    top_spend_cat = max(category_breakdown, key=lambda r: r["total_spend"])
    non_empty_bands = [b for b in credit_curve if b["default_rate"] is not None and b["transactions"] > 0]
    highest_risk_band = max(non_empty_bands, key=lambda b: b["default_rate"]) if non_empty_bands else None

    headline = (
        f"{top_spend_cat['category']} leads purchase value at "
        f"${top_spend_cat['total_spend']:,.0f}, while "
        f"{highest_default_prov['provider']} records the highest default rate "
        f"({highest_default_prov['default_rate']:.2f}%)."
    )
    detail = (
        f"{highest_on_time_prov['provider']} leads on-time repayment at "
        f"{highest_on_time_prov['on_time_rate']:.2f}% across {len(work):,} filtered transactions."
    )

    return {
        "repayment_series": repayment_series,
        "provider_rankings": provider_rankings,
        "category_breakdown": category_breakdown,
        "heatmaps": {
            "provider_category": provider_category_hm,
            "category_outcome": category_outcome_hm,
            "credit_outcome": credit_outcome_hm,
        },
        "credit_curve": credit_curve,
        "intelligence": {
            "headline": headline,
            "detail": detail,
            "highest_default_provider": highest_default_prov,
            "highest_on_time_provider": highest_on_time_prov,
            "top_spend_category": top_spend_cat,
            "highest_risk_band": highest_risk_band,
        },
    }
