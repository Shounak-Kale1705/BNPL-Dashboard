"""Cached dataset loading and validation for BNPL Insight Lab."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from .config import DEFAULT_DATA_CANDIDATES, REQUIRED_COLUMNS


class DatasetNotFoundError(FileNotFoundError):
    """Raised when cleaned_bnpl.csv cannot be located."""


class DatasetSchemaError(ValueError):
    """Raised when cleaned_bnpl.csv is missing required columns."""


def resolve_dataset_path() -> Path:
    """Locate cleaned_bnpl.csv using robust relative candidate paths."""
    for candidate in DEFAULT_DATA_CANDIDATES:
        if candidate.is_file():
            return candidate
    searched = ", ".join(str(p) for p in DEFAULT_DATA_CANDIDATES)
    raise DatasetNotFoundError(
        f"Processed dataset 'cleaned_bnpl.csv' not found. Searched: {searched}"
    )


@lru_cache(maxsize=1)
def load_dataset() -> pd.DataFrame:
    """Load and validate cleaned_bnpl.csv once per process."""
    path = resolve_dataset_path()
    df = pd.read_csv(path)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DatasetSchemaError(f"Dataset is missing required columns: {missing}")
    return df


def get_dataset_metadata() -> dict[str, Any]:
    """Return factual metadata about the loaded dataset."""
    df = load_dataset()
    path = resolve_dataset_path()
    return {
        "file_name": path.name,
        "total_records": int(len(df)),
        "column_count": int(len(df.columns)),
        "providers_count": int(df["BNPL_Provider"].dropna().nunique()),
        "categories_count": int(df["Purchase_Category"].dropna().nunique()),
        "statuses_count": int(df["Repayment_Status"].dropna().nunique()),
        "age_range": {
            "min": int(df["Customer_Age"].min()),
            "max": int(df["Customer_Age"].max()),
        },
        "purchase_amount_range": {
            "min": float(df["Purchase_Amount"].min()),
            "q99": int(df["Purchase_Amount"].quantile(0.99)),
            "max": float(df["Purchase_Amount"].max()),
        },
    }
