"""FastAPI entrypoint for BNPL Insight Lab (local & Vercel serverless)."""

from __future__ import annotations

import csv
import io
import logging
from typing import Any, Iterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.analytics import (
    apply_filters,
    compute_bento_insights,
    compute_kpis,
    compute_network_tables,
    get_filter_options,
    query_transactions,
)
from backend.config import (
    APP_ENV,
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
    DEFAULT_PAGE_SIZE,
    EXPLORER_COLUMNS,
    FRONTEND_DIR,
    MAX_PAGE_SIZE,
)
from backend.data_loader import (
    DatasetNotFoundError,
    DatasetSchemaError,
    get_dataset_metadata,
    load_dataset,
)
from backend.visualizations import (
    build_category_economics_chart,
    build_credit_default_chart,
    build_customer_risk_chart,
    build_provider_mix_chart,
    build_relationship_network_chart,
    build_repayment_mix_chart,
)

logger = logging.getLogger("bnpl_insight_lab")

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Full-stack BNPL repayment behaviour analytics and customer risk "
        "intelligence API powered by FastAPI, Pandas, NumPy, and Plotly."
    ),
)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )


# ----------------------------- Pydantic Schemas -----------------------------


class FilterRequest(BaseModel):
    """Global filter parameters matching app.py sidebar controls."""

    model_config = ConfigDict(extra="ignore")

    providers: list[str] | None = None
    categories: list[str] | None = None
    statuses: list[str] | None = None
    age_min: int | None = Field(default=None, ge=0, le=120)
    age_max: int | None = Field(default=None, ge=0, le=120)
    amount_min: float | None = Field(default=None, ge=0)
    amount_max: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_ranges(self) -> "FilterRequest":
        if (
            self.age_min is not None
            and self.age_max is not None
            and self.age_min > self.age_max
        ):
            raise ValueError("age_min cannot be greater than age_max")
        if (
            self.amount_min is not None
            and self.amount_max is not None
            and self.amount_min > self.amount_max
        ):
            raise ValueError("amount_min cannot be greater than amount_max")
        return self


class DashboardFilterRequest(FilterRequest):
    """Filter payload plus optional initial pagination for dashboard sync."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
    search: str | None = Field(default=None, max_length=200)
    sort_by: str | None = None
    sort_dir: str = Field(default="asc", pattern="^(asc|desc)$")
    include_charts: bool = True
    include_3d: bool = True


class TransactionQueryRequest(FilterRequest):
    """Request payload for paginated transaction explorer."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
    search: str | None = Field(default=None, max_length=200)
    sort_by: str | None = None
    sort_dir: str = Field(default="asc", pattern="^(asc|desc)$")


# ---------------------------- Exception Handlers ----------------------------


@app.exception_handler(DatasetNotFoundError)
async def dataset_not_found_handler(
    _request: Request, exc: DatasetNotFoundError
) -> JSONResponse:
    logger.error("Dataset not found: %s", exc)
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(DatasetSchemaError)
async def dataset_schema_handler(
    _request: Request, exc: DatasetSchemaError
) -> JSONResponse:
    logger.error("Dataset schema error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred while processing the request."},
    )


# --------------------------------- Helpers ----------------------------------


def _filter_dataframe(payload: FilterRequest):
    df_all = load_dataset()
    return apply_filters(
        df_all,
        providers=payload.providers,
        categories=payload.categories,
        statuses=payload.statuses,
        age_min=payload.age_min,
        age_max=payload.age_max,
        amount_min=payload.amount_min,
        amount_max=payload.amount_max,
    )


def _iter_csv_rows(df) -> Iterator[bytes]:
    """Stream CSV chunks so exports bypass serverless buffered body limits."""
    cols = [c for c in EXPLORER_COLUMNS if c in df.columns]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(cols)
    yield buffer.getvalue().encode("utf-8")
    buffer.seek(0)
    buffer.truncate(0)

    chunk_size = 2000
    export_df = df[cols]
    for start in range(0, len(export_df), chunk_size):
        chunk = export_df.iloc[start : start + chunk_size]
        writer.writerows(chunk.itertuples(index=False, name=None))
        yield buffer.getvalue().encode("utf-8")
        buffer.seek(0)
        buffer.truncate(0)


# ------------------------------ API Endpoints -------------------------------


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return API status, application name, and dataset availability."""
    try:
        meta = get_dataset_metadata()
        dataset_available = True
        dataset_error = None
    except (DatasetNotFoundError, DatasetSchemaError) as exc:
        meta = None
        dataset_available = False
        dataset_error = str(exc)

    return {
        "status": "ok" if dataset_available else "degraded",
        "app_name": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "backend_available": True,
        "dataset_available": dataset_available,
        "dataset_error": dataset_error,
        "dataset": meta,
    }


@app.get("/api/filters")
def get_filters() -> dict[str, Any]:
    """Return available filter values and default bounds."""
    return get_filter_options()


@app.get("/api/dashboard/overview")
def dashboard_overview() -> dict[str, Any]:
    """Return the five KPIs for the default Streamlit filter view plus metadata."""
    df_all = load_dataset()
    df_default = apply_filters(df_all)
    return {
        "kpis": compute_kpis(df_default),
        "dataset": get_dataset_metadata(),
        "default_filters": get_filter_options(df_all),
        "is_empty": bool(df_default.empty),
    }


@app.post("/api/dashboard/filter")
def dashboard_filter(payload: DashboardFilterRequest) -> dict[str, Any]:
    """Return synchronized KPIs, charts, network tables, and table page."""
    df_all = load_dataset()
    df_filtered = apply_filters(
        df_all,
        providers=payload.providers,
        categories=payload.categories,
        statuses=payload.statuses,
        age_min=payload.age_min,
        age_max=payload.age_max,
        amount_min=payload.amount_min,
        amount_max=payload.amount_max,
    )

    kpis = compute_kpis(df_filtered)

    if df_filtered.empty:
        return {
            "is_empty": True,
            "kpis": kpis,
            "dataset_total_rows": int(len(df_all)),
            "charts": {
                "repayment_mix": None,
                "provider_mix": None,
                "category_economics": None,
                "credit_default": None,
                "relationship_network": None,
                "customer_risk": None,
            },
            "network_tables": {"provider_category": [], "category_outcome": []},
            "risk_sample_count": 0,
            "insights": compute_bento_insights(df_filtered),
            "transactions": {
                "columns": list(EXPLORER_COLUMNS),
                "rows": [],
                "pagination": {
                    "page": 1,
                    "page_size": payload.page_size,
                    "total_rows": 0,
                    "total_pages": 1,
                },
            },
        }

    charts: dict[str, Any] = {}
    network_tables: dict[str, list[dict[str, Any]]] = {
        "provider_category": [],
        "category_outcome": [],
    }
    risk_sample_count = 0

    if payload.include_charts:
        charts["repayment_mix"] = build_repayment_mix_chart(df_filtered)
        charts["provider_mix"] = build_provider_mix_chart(df_filtered)
        charts["category_economics"] = build_category_economics_chart(df_filtered)
        charts["credit_default"] = build_credit_default_chart(df_filtered)

    if payload.include_3d:
        charts["relationship_network"] = build_relationship_network_chart(df_filtered)
        network_tables = compute_network_tables(df_filtered)
        risk_fig, risk_sample_count = build_customer_risk_chart(df_filtered)
        charts["customer_risk"] = risk_fig

    transactions = query_transactions(
        df_filtered,
        search=payload.search,
        page=payload.page,
        page_size=payload.page_size,
        sort_by=payload.sort_by,
        sort_dir=payload.sort_dir,
    )

    return {
        "is_empty": False,
        "kpis": kpis,
        "dataset_total_rows": int(len(df_all)),
        "charts": charts,
        "network_tables": network_tables,
        "risk_sample_count": risk_sample_count,
        "insights": compute_bento_insights(df_filtered),
        "transactions": transactions,
    }


@app.post("/api/charts/relationship-network")
def relationship_network(payload: FilterRequest) -> dict[str, Any]:
    """Return 3D Provider → Category → Repayment Outcome network figure & tables."""
    df_filtered = _filter_dataframe(payload)
    if df_filtered.empty:
        return {
            "is_empty": True,
            "total_transactions": 0,
            "figure": None,
            "tables": {"provider_category": [], "category_outcome": []},
        }

    return {
        "is_empty": False,
        "total_transactions": int(len(df_filtered)),
        "figure": build_relationship_network_chart(df_filtered),
        "tables": compute_network_tables(df_filtered),
    }


@app.post("/api/charts/customer-risk")
def customer_risk(payload: FilterRequest) -> dict[str, Any]:
    """Return 3D customer risk landscape scatter figure."""
    df_filtered = _filter_dataframe(payload)
    if df_filtered.empty:
        return {
            "is_empty": True,
            "total_transactions": 0,
            "sampled_count": 0,
            "figure": None,
        }

    fig, sampled_count = build_customer_risk_chart(df_filtered)
    return {
        "is_empty": False,
        "total_transactions": int(len(df_filtered)),
        "sampled_count": sampled_count,
        "figure": fig,
    }


@app.post("/api/transactions")
def list_transactions(payload: TransactionQueryRequest) -> dict[str, Any]:
    """Return filtered, searched, sorted, paginated transactions."""
    df_filtered = _filter_dataframe(payload)
    return query_transactions(
        df_filtered,
        search=payload.search,
        page=payload.page,
        page_size=payload.page_size,
        sort_by=payload.sort_by,
        sort_dir=payload.sort_dir,
    )


@app.post("/api/export/csv")
def export_csv(payload: FilterRequest) -> StreamingResponse:
    """Stream filtered transaction records as a downloadable CSV."""
    df_filtered = _filter_dataframe(payload)
    if df_filtered.empty:
        raise HTTPException(
            status_code=400,
            detail="No transactions match the selected filters to export.",
        )

    headers = {
        "Content-Disposition": 'attachment; filename="bnpl_filtered_transactions.csv"',
        "X-Total-Rows": str(len(df_filtered)),
    }
    return StreamingResponse(
        _iter_csv_rows(df_filtered),
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )


# ------------------------ Frontend Static Asset Serving ---------------------
# Mounted after API routes so /api/* always takes precedence.
# Vercel automatically promotes StaticFiles mounts to its Edge CDN.

if (FRONTEND_DIR / "css").is_dir():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").is_dir():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
if (FRONTEND_DIR / "assets").is_dir():
    app.mount(
        "/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets"
    )


@app.get("/")
def serve_index() -> FileResponse:
    """Serve the frontend SPA entry page."""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(str(index_path), media_type="text/html; charset=utf-8")
