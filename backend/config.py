"""Configuration and shared constants for BNPL Insight Lab backend."""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "BNPL Insight Lab"
APP_VERSION = "2.0.0"
APP_ENV = os.getenv("APP_ENV", "production")

# Resolve repository root reliably on both local machines and Vercel serverless.
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

DATA_FILE_ENV = os.getenv("BNPL_DATA_PATH", "").strip()
DEFAULT_DATA_CANDIDATES = [
    *([Path(DATA_FILE_ENV)] if DATA_FILE_ENV else []),
    PROJECT_ROOT / "data" / "cleaned_bnpl.csv",
    PROJECT_ROOT / "cleaned_bnpl.csv",
    Path.cwd() / "data" / "cleaned_bnpl.csv",
    Path.cwd() / "cleaned_bnpl.csv",
]

FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Exact required columns from the existing Streamlit app (app.py).
REQUIRED_COLUMNS = [
    "Customer_Age",
    "Annual_Income",
    "Credit_Score",
    "Purchase_Category",
    "BNPL_Provider",
    "Purchase_Amount",
    "Repayment_Status",
]

# Exact transaction explorer & CSV export columns from app.py.
EXPLORER_COLUMNS = [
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

# Exact repayment status order from app.py.
STATUS_ORDER = ["Paid On Time", "Late Payment", "Defaulted"]

# Credit score bins & labels from app.py.
CREDIT_EDGES = [0, 450, 550, 600, 650, 700, 750, 850]
CREDIT_LABELS = [
    "≤450",
    "451–550",
    "551–600",
    "601–650",
    "651–700",
    "701–750",
    "751–850",
]

# Customer risk landscape sampling cap from app.py.
RISK_SAMPLE_MAX_POINTS = 2500
RISK_SAMPLE_RANDOM_STATE = 42

# Pagination defaults for transaction explorer.
DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 200

# Unified dark charcoal + muted mint/lime Bento palette.
THEME = {
    "bg_outer": "#414346",
    "bg_main": "#191C1E",
    "bg_card": "#202325",
    "bg_secondary": "#262A2D",
    "bg_elevated": "#303437",
    "border": "#363B3E",
    "mint": "#72B49A",
    "lime": "#C4E2A5",
    "pale_yellow": "#E8EFC0",
    "lavender": "#D8D3E8",
    "warning": "#E7C17A",
    "accent": "#E58F91",
    "positive": "#72B49A",
    "text_primary": "#F4F5F3",
    "text_secondary": "#B1B6B5",
    "text_muted": "#858E8D",
    "grid": "rgba(133, 142, 141, 0.18)",
    "provider_node": "#72B49A",
    "category_node": "#D8D3E8",
}

STATUS_COLORS = {
    "Paid On Time": THEME["mint"],
    "Late Payment": THEME["lime"],
    "Defaulted": THEME["accent"],
}

# CORS origins from environment (same-origin on Vercel needs no wildcard CORS).
_raw_cors = os.getenv("CORS_ORIGINS", "").strip()
CORS_ORIGINS = [origin.strip() for origin in _raw_cors.split(",") if origin.strip()]
