"""Comprehensive API endpoint, analytical parity, and payload-size tests."""

from __future__ import annotations

import csv
import io
import json
import math
import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.index import app  # noqa: E402

client = TestClient(app)

STATUSES = ["Paid On Time", "Late Payment", "Defaulted"]
CREDIT_EDGES = [0, 450, 550, 600, 650, 700, 750, 850]
CREDIT_LABELS = ["≤450", "451–550", "551–600", "601–650", "651–700", "701–750", "751–850"]
SHOW_COLS = [
    "Transaction_ID",
    "Customer_Age",
    "Gender",
    "Annual_Income",
    "Credit_Score",
    "Purchase_Category",
    "BNPL_Provider",
    "Purchase_Amount",
    "Repayment_Status",
]


def ref_filter(df_all: pd.DataFrame, payload: dict) -> pd.DataFrame:
    """Exact replica of app.py filtering logic."""
    providers = sorted(df_all["BNPL_Provider"].dropna().unique().tolist())
    categories = sorted(df_all["Purchase_Category"].dropna().unique().tolist())
    age_min_def, age_max_def = int(df_all["Customer_Age"].min()), int(df_all["Customer_Age"].max())
    amt_max_def = max(int(df_all["Purchase_Amount"].quantile(0.99)), 1)

    sel_p = providers if payload.get("providers") is None else payload["providers"]
    sel_c = categories if payload.get("categories") is None else payload["categories"]
    sel_s = STATUSES if payload.get("statuses") is None else payload["statuses"]
    a0 = age_min_def if payload.get("age_min") is None else payload["age_min"]
    a1 = age_max_def if payload.get("age_max") is None else payload["age_max"]
    m0 = 0 if payload.get("amount_min") is None else payload["amount_min"]
    m1 = amt_max_def if payload.get("amount_max") is None else payload["amount_max"]

    return df_all[
        df_all["BNPL_Provider"].isin(sel_p)
        & df_all["Purchase_Category"].isin(sel_c)
        & df_all["Repayment_Status"].isin(sel_s)
        & df_all["Customer_Age"].between(a0, a1)
        & df_all["Purchase_Amount"].between(m0, m1)
    ].copy()


def contains_bdata(obj) -> bool:
    if isinstance(obj, dict):
        if "bdata" in obj and "dtype" in obj:
            return True
        return any(contains_bdata(v) for v in obj.values())
    if isinstance(obj, list):
        return any(contains_bdata(v) for v in obj)
    return False


def assert_close(a: float, b: float, label: str, tol: float = 1e-6) -> None:
    assert math.isclose(a, b, rel_tol=tol, abs_tol=tol), f"{label}: API={a} vs REF={b}"


def run_all() -> dict:
    df_all = pd.read_csv(ROOT / "data" / "cleaned_bnpl.csv")
    report = {"scenarios": [], "endpoints": {}, "payload_sizes_kb": {}, "static_assets": {}}

    # 1. Health check
    r = client.get("/api/health")
    assert r.status_code == 200, r.text
    health = r.json()
    assert health["status"] == "ok"
    assert health["dataset_available"] is True
    assert health["dataset"]["total_records"] == len(df_all)
    report["endpoints"]["GET /api/health"] = "PASS"

    # 2. Filter options
    r = client.get("/api/filters")
    assert r.status_code == 200, r.text
    filters = r.json()
    assert filters["providers"] == sorted(df_all["BNPL_Provider"].dropna().unique().tolist())
    assert filters["categories"] == sorted(df_all["Purchase_Category"].dropna().unique().tolist())
    assert filters["statuses"] == STATUSES
    assert filters["purchase_amount"]["default_max"] == int(df_all["Purchase_Amount"].quantile(0.99))
    report["endpoints"]["GET /api/filters"] = "PASS"

    # 3. Overview endpoint
    r = client.get("/api/dashboard/overview")
    assert r.status_code == 200, r.text
    ov = r.json()
    ref_def = ref_filter(df_all, {})
    assert ov["kpis"]["total_transactions"] == len(ref_def)
    assert_close(ov["kpis"]["default_rate"], (ref_def["Repayment_Status"] == "Defaulted").mean() * 100, "ov.default_rate")
    assert_close(ov["kpis"]["late_payment_rate"], (ref_def["Repayment_Status"] == "Late Payment").mean() * 100, "ov.late_rate")
    assert_close(ov["kpis"]["paid_on_time_rate"], (ref_def["Repayment_Status"] == "Paid On Time").mean() * 100, "ov.on_time_rate")
    assert_close(ov["kpis"]["total_purchase_value"], ref_def["Purchase_Amount"].sum(), "ov.spend")
    report["endpoints"]["GET /api/dashboard/overview"] = "PASS"

    # 4. Parity scenarios on POST /api/dashboard/filter
    scenarios = [
        ("Default Streamlit filter (0..q99)", {}),
        ("Single provider (Klarna)", {"providers": ["Klarna"]}),
        (
            "Multi-filter combo (Affirm/Afterpay, Travel/Electronics, 25-45, $100-$2500)",
            {
                "providers": ["Affirm", "Afterpay"],
                "categories": ["Travel", "Electronics"],
                "age_min": 25,
                "age_max": 45,
                "amount_min": 100,
                "amount_max": 2500,
            },
        ),
        ("Defaulted outcome only", {"statuses": ["Defaulted"]}),
        (
            "Full dataset range (0..abs max)",
            {"amount_min": 0, "amount_max": int(df_all["Purchase_Amount"].max())},
        ),
        ("Empty selection", {"providers": []}),
    ]

    for name, payload in scenarios:
        ref_df = ref_filter(df_all, payload)
        resp = client.post("/api/dashboard/filter", json=payload)
        assert resp.status_code == 200, f"{name}: {resp.text}"
        data = resp.json()
        size_kb = len(resp.content) / 1024.0
        report["payload_sizes_kb"][name] = round(size_kb, 1)
        assert size_kb < 4500, f"Payload exceeds Vercel 4.5 MB limit: {size_kb:.1f} KB"
        assert not contains_bdata(data), f"Found undecoded Plotly bdata in {name}"

        k = data["kpis"]
        assert k["total_transactions"] == len(ref_df), f"{name}: count mismatch"

        if ref_df.empty:
            assert data["is_empty"] is True
            report["scenarios"].append({"name": name, "rows": 0, "status": "PASS", "payload_kb": round(size_kb, 1)})
            continue

        assert_close(k["default_rate"], (ref_df["Repayment_Status"] == "Defaulted").mean() * 100, f"{name}.default")
        assert_close(k["late_payment_rate"], (ref_df["Repayment_Status"] == "Late Payment").mean() * 100, f"{name}.late")
        assert_close(k["paid_on_time_rate"], (ref_df["Repayment_Status"] == "Paid On Time").mean() * 100, f"{name}.on_time")
        assert_close(k["total_purchase_value"], ref_df["Purchase_Amount"].sum(), f"{name}.spend")

        # Verify Repayment Mix chart counts match
        ref_counts = ref_df["Repayment_Status"].value_counts().reindex(STATUSES).fillna(0)
        pie_trace = data["charts"]["repayment_mix"]["data"][0]
        api_counts = dict(zip(pie_trace["labels"], pie_trace["values"]))
        for st_name in STATUSES:
            assert_close(api_counts.get(st_name, 0), float(ref_counts[st_name]), f"{name}.pie.{st_name}")

        # Verify Category Economics totals match
        ref_cat = ref_df.groupby("Purchase_Category")["Purchase_Amount"].sum().to_dict()
        cat_trace = data["charts"]["category_economics"]["data"][0]
        api_cat = dict(zip(cat_trace["y"], cat_trace["x"]))
        for cat_name, spend_val in ref_cat.items():
            assert_close(api_cat[cat_name], float(spend_val), f"{name}.cat.{cat_name}")

        # Verify Credit Score default curve matches
        work = ref_df.copy()
        work["Credit_Band"] = pd.cut(work["Credit_Score"], bins=CREDIT_EDGES, labels=CREDIT_LABELS, include_lowest=True)
        ref_credit = (
            work.assign(Default=(work["Repayment_Status"] == "Defaulted").astype(int))
            .groupby("Credit_Band", observed=False)["Default"]
            .mean()
            .mul(100)
        )
        cr_trace = data["charts"]["credit_default"]["data"][0]
        for label_val, api_y in zip(cr_trace["x"], cr_trace["y"]):
            ref_y = ref_credit.loc[label_val]
            if pd.isna(ref_y):
                assert api_y is None
            else:
                assert_close(api_y, float(ref_y), f"{name}.credit.{label_val}")

        # Verify Network edge tables sum to len(ref_df)
        pc_sum = sum(row["transactions"] for row in data["network_tables"]["provider_category"])
        co_sum = sum(row["transactions"] for row in data["network_tables"]["category_outcome"])
        assert pc_sum == len(ref_df), f"{name}: provider->category edge sum mismatch"
        assert co_sum == len(ref_df), f"{name}: category->outcome edge sum mismatch"

        # Verify Customer Risk sample count matches min(2500, len(ref_df))
        assert data["risk_sample_count"] == min(2500, len(ref_df))

        # Verify additive Bento insights parity
        insights = data["insights"]
        assert sum(r["total"] for r in insights["repayment_series"]["by_provider"]) == len(ref_df)
        assert sum(r["total"] for r in insights["repayment_series"]["by_category"]) == len(ref_df)
        assert sum(r["total"] for r in insights["repayment_series"]["by_credit_band"]) == len(ref_df)
        assert sum(r["transactions"] for r in insights["provider_rankings"]) == len(ref_df)
        assert_close(
            sum(r["total_spend"] for r in insights["provider_rankings"]),
            float(ref_df["Purchase_Amount"].sum()),
            f"{name}.provider_rankings.spend",
        )
        assert sum(sum(row) for row in insights["heatmaps"]["provider_category"]["z_counts"]) == len(ref_df)
        assert sum(sum(row) for row in insights["heatmaps"]["category_outcome"]["z_counts"]) == len(ref_df)
        assert sum(sum(row) for row in insights["heatmaps"]["credit_outcome"]["z_counts"]) == len(ref_df)
        assert insights["intelligence"]["headline"]

        report["scenarios"].append(
            {
                "name": name,
                "rows": len(ref_df),
                "default_rate": round(k["default_rate"], 4),
                "late_rate": round(k["late_payment_rate"], 4),
                "on_time_rate": round(k["paid_on_time_rate"], 4),
                "total_spend": round(k["total_purchase_value"], 2),
                "payload_kb": round(size_kb, 1),
                "status": "PASS",
            }
        )

    report["endpoints"]["POST /api/dashboard/filter"] = "PASS"

    # 5. Standalone 3D Relationship Network endpoint
    r = client.post("/api/charts/relationship-network", json={"providers": ["Sezzle"]})
    assert r.status_code == 200 and r.json()["is_empty"] is False
    assert r.json()["total_transactions"] == len(ref_filter(df_all, {"providers": ["Sezzle"]}))
    assert not contains_bdata(r.json())
    report["endpoints"]["POST /api/charts/relationship-network"] = "PASS"

    # 6. Standalone Customer Risk endpoint
    r = client.post("/api/charts/customer-risk", json={"providers": ["Sezzle"]})
    assert r.status_code == 200 and r.json()["is_empty"] is False
    assert r.json()["sampled_count"] == min(2500, len(ref_filter(df_all, {"providers": ["Sezzle"]})))
    assert not contains_bdata(r.json())
    report["endpoints"]["POST /api/charts/customer-risk"] = "PASS"

    # 7. Transaction explorer: search, sort, pagination
    r = client.post(
        "/api/transactions",
        json={"providers": ["Klarna"], "search": "Travel", "page": 2, "page_size": 15, "sort_by": "Purchase_Amount", "sort_dir": "desc"},
    )
    assert r.status_code == 200, r.text
    tx = r.json()
    assert len(tx["rows"]) == 15
    assert tx["pagination"]["page"] == 2
    amounts = [row["Purchase_Amount"] for row in tx["rows"]]
    assert amounts == sorted(amounts, reverse=True)
    report["endpoints"]["POST /api/transactions"] = "PASS"

    # 8. CSV export parity check
    combo_payload = {"providers": ["Affirm"], "categories": ["Travel"], "statuses": ["Defaulted"]}
    r = client.post("/api/export/csv", json=combo_payload)
    assert r.status_code == 200, r.text
    assert "text/csv" in r.headers["content-type"]
    rows = list(csv.reader(io.StringIO(r.text)))
    ref_combo = ref_filter(df_all, combo_payload)
    assert rows[0] == SHOW_COLS
    assert len(rows) - 1 == len(ref_combo)
    assert int(r.headers["x-total-rows"]) == len(ref_combo)

    # Empty CSV returns 400
    r_empty = client.post("/api/export/csv", json={"providers": []})
    assert r_empty.status_code == 400

    # Validation error returns 422
    r_bad = client.post("/api/dashboard/filter", json={"age_min": 50, "age_max": 20})
    assert r_bad.status_code == 422
    report["endpoints"]["POST /api/export/csv"] = "PASS"

    # 9. Static frontend asset serving (Bento layout files)
    for asset_path in [
        "/",
        "/css/variables.css",
        "/css/layout.css",
        "/css/components.css",
        "/css/responsive.css",
        "/js/api.js",
        "/js/dashboard.js",
        "/js/charts.js",
        "/js/filters.js",
        "/js/table.js",
        "/assets/icons/favicon.svg",
    ]:
        ar = client.get(asset_path)
        assert ar.status_code == 200, f"Asset {asset_path} returned {ar.status_code}"
        report["static_assets"][asset_path] = len(ar.content)

    print(json.dumps(report, indent=2))
    print("\nALL API, PARITY, PAYLOAD, AND STATIC ASSET CHECKS PASSED!")


if __name__ == "__main__":
    run_all()
