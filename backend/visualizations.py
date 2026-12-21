"""Plotly figure builders mirroring app.py charts with fintech dark styling."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .analytics import (
    compute_category_economics,
    compute_credit_default_curve,
    compute_provider_mix,
    compute_repayment_counts,
)
from .config import (
    RISK_SAMPLE_MAX_POINTS,
    RISK_SAMPLE_RANDOM_STATE,
    STATUS_COLORS,
    STATUS_ORDER,
    THEME,
)


def _to_plain_json(obj: Any) -> Any:
    """Recursively convert Plotly/NumPy objects (including binary dicts) to JSON lists."""
    if isinstance(obj, dict):
        # Plotly 6+/7+ encodes numeric arrays as {"dtype": ..., "bdata": ...}.
        # Decode them back to plain Python lists for maximum Plotly.js compatibility.
        if "bdata" in obj and "dtype" in obj and len(obj) <= 3:
            import base64

            raw = base64.b64decode(obj["bdata"])
            arr = np.frombuffer(raw, dtype=np.dtype(obj["dtype"]))
            if "shape" in obj:
                shape_str = obj["shape"]
                shape = tuple(int(s.strip()) for s in str(shape_str).split(","))
                arr = arr.reshape(shape)
            return _to_plain_json(arr.tolist())
        return {str(k): _to_plain_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain_json(item) for item in obj]
    if isinstance(obj, np.ndarray):
        return _to_plain_json(obj.tolist())
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        val = float(obj)
        return None if (math.isnan(val) or math.isinf(val)) else val
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if pd.isna(obj) if not isinstance(obj, (str, bytes, bool, int)) else False:
        return None
    return obj


def _serialize_figure(fig: go.Figure) -> dict[str, Any]:
    """Convert a Plotly Figure to a clean, browser-ready JSON dict."""
    fig_dict = fig.to_plotly_json()
    return _to_plain_json(fig_dict)


def _apply_common_layout(fig: go.Figure, height: int) -> None:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, sans-serif",
            color=THEME["text_primary"],
            size=12,
        ),
        hoverlabel=dict(
            bgcolor="#191C1E",
            bordercolor=THEME["border"],
            font=dict(
                family="Inter, -apple-system, BlinkMacSystemFont, sans-serif",
                color=THEME["text_primary"],
                size=12,
            ),
        ),
    )


def build_repayment_mix_chart(df: pd.DataFrame) -> dict[str, Any]:
    """Donut chart: repayment outcome distribution."""
    total = int(len(df))
    counts = compute_repayment_counts(df)
    fig = px.pie(
        counts,
        names="Repayment outcome",
        values="Transactions",
        hole=0.68,
        color="Repayment outcome",
        color_discrete_map=STATUS_COLORS,
        category_orders={"Repayment outcome": STATUS_ORDER},
    )
    fig.update_traces(
        textposition="outside",
        textinfo="percent+label",
        textfont=dict(color=THEME["text_primary"], size=12),
        marker=dict(line=dict(color=THEME["bg_card"], width=3)),
        hovertemplate="<b>%{label}</b><br>Transactions: %{value:,}<br>Share: %{percent}<extra></extra>",
        pull=[0.01, 0.01, 0.02],
    )
    _apply_common_layout(fig, height=340)
    fig.update_layout(
        showlegend=False,
        margin=dict(t=24, b=18, l=24, r=24),
        annotations=[
            dict(
                text=f"<b>{total:,}</b><br><span style='font-size:11px;color:{THEME['text_secondary']}'>transactions</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=20, color=THEME["text_primary"]),
            )
        ],
    )
    return _serialize_figure(fig)


def build_provider_mix_chart(df: pd.DataFrame) -> dict[str, Any]:
    """Stacked bar chart: provider repayment mix (%)."""
    mix = compute_provider_mix(df)
    fig = px.bar(
        mix,
        x="BNPL_Provider",
        y="Share",
        color="Outcome",
        barmode="stack",
        color_discrete_map=STATUS_COLORS,
        category_orders={"Outcome": STATUS_ORDER},
        text_auto=".1f",
    )
    fig.update_traces(
        textfont=dict(size=11, color="#191C1E"),
        hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y:.2f}%<extra></extra>",
    )
    _apply_common_layout(fig, height=340)
    fig.update_layout(
        yaxis_title="Share of provider transactions (%)",
        xaxis_title="",
        legend_title="",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(color=THEME["text_secondary"], size=11),
        ),
        margin=dict(t=36, b=24, l=50, r=14),
        bargap=0.32,
    )
    fig.update_xaxes(showgrid=False, tickfont=dict(color=THEME["text_primary"]))
    fig.update_yaxes(
        gridcolor=THEME["grid"],
        range=[0, 100.5],
        tickfont=dict(color=THEME["text_secondary"]),
        title_font=dict(color=THEME["text_secondary"], size=11),
    )
    return _serialize_figure(fig)


def build_category_economics_chart(df: pd.DataFrame) -> dict[str, Any]:
    """Horizontal bar chart: total purchase value by category."""
    cat = compute_category_economics(df)
    fig = px.bar(
        cat,
        x="Total_Spend",
        y="Purchase_Category",
        orientation="h",
        color="Total_Spend",
        color_continuous_scale=["#2D3C36", THEME["mint"], THEME["lime"]],
        custom_data=["Transactions"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Total Purchase Value: $%{x:,.0f}<br>"
            "Transactions: %{customdata[0]:,}<extra></extra>"
        ),
        marker=dict(line=dict(width=0)),
    )
    _apply_common_layout(fig, height=340)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Total purchase value (USD)",
        yaxis_title="",
        margin=dict(t=16, b=40, l=115, r=18),
        bargap=0.28,
    )
    fig.update_xaxes(
        gridcolor=THEME["grid"],
        tickprefix="$",
        tickfont=dict(color=THEME["text_secondary"]),
        title_font=dict(color=THEME["text_secondary"], size=11),
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(color=THEME["text_primary"]))
    return _serialize_figure(fig)


def build_credit_default_chart(df: pd.DataFrame) -> dict[str, Any]:
    """Line chart: default rate (%) by credit-score band."""
    credit = compute_credit_default_curve(df)
    # Convert categorical Credit_Band to plain strings for clean serialization.
    credit["Credit_Band"] = credit["Credit_Band"].astype(str)
    fig = px.line(credit, x="Credit_Band", y="Default rate", markers=True)
    fig.update_traces(
        line=dict(color=THEME["accent"], width=3, shape="spline", smoothing=0.35),
        marker=dict(
            size=9,
            color=THEME["accent"],
            line=dict(color=THEME["text_primary"], width=1.5),
        ),
        fill="tozeroy",
        fillcolor="rgba(229, 143, 145, 0.12)",
        hovertemplate="<b>Credit Band: %{x}</b><br>Default rate: %{y:.2f}%<extra></extra>",
    )
    _apply_common_layout(fig, height=340)
    fig.update_layout(
        xaxis_title="Credit score band",
        yaxis_title="Default rate (%)",
        margin=dict(t=16, b=44, l=50, r=18),
    )
    fig.update_xaxes(
        showgrid=False,
        tickfont=dict(color=THEME["text_secondary"]),
        title_font=dict(color=THEME["text_secondary"], size=11),
    )
    fig.update_yaxes(
        gridcolor=THEME["grid"],
        tickfont=dict(color=THEME["text_secondary"]),
        title_font=dict(color=THEME["text_secondary"], size=11),
        rangemode="tozero",
    )
    return _serialize_figure(fig)


def build_relationship_network_chart(df: pd.DataFrame) -> dict[str, Any]:
    """3D relationship network: BNPL Provider → Purchase Category → Repayment Outcome."""
    provider_category = (
        df.groupby(["BNPL_Provider", "Purchase_Category"])
        .size()
        .reset_index(name="transactions")
    )
    category_outcome = (
        df.groupby(["Purchase_Category", "Repayment_Status"])
        .size()
        .reset_index(name="transactions")
    )

    provider_names = sorted(df["BNPL_Provider"].dropna().unique().tolist())
    category_names = sorted(df["Purchase_Category"].dropna().unique().tolist())
    outcome_names = [s for s in STATUS_ORDER if s in df["Repayment_Status"].unique()]

    def layer_positions(names: list[str], x_value: float) -> dict[str, tuple[float, float]]:
        if not names:
            return {}
        if len(names) == 1:
            y_values = [0.0]
        else:
            y_values = np.linspace(1.0, -1.0, len(names)).tolist()
        return {name: (x_value, float(y)) for name, y in zip(names, y_values)}

    provider_pos = layer_positions(provider_names, 0.0)
    category_pos = layer_positions(category_names, 1.0)
    outcome_pos = layer_positions(outcome_names, 2.0)

    node_colors = {
        "Provider": THEME["provider_node"],
        "Category": THEME["category_node"],
        "Paid On Time": THEME["positive"],
        "Late Payment": THEME["warning"],
        "Defaulted": THEME["accent"],
    }

    fig = go.Figure()
    all_edge_counts = (
        provider_category["transactions"].tolist()
        + category_outcome["transactions"].tolist()
    )
    max_edge_count = max(all_edge_counts) if all_edge_counts else 1

    edge_hover_x: list[float] = []
    edge_hover_y: list[float] = []
    edge_hover_z: list[float] = []
    edge_hover_text: list[str] = []

    # Provider → Category edges
    for _, row in provider_category.iterrows():
        provider = row["BNPL_Provider"]
        category = row["Purchase_Category"]
        count = int(row["transactions"])
        x0, y0 = provider_pos[provider]
        x1, y1 = category_pos[category]
        width = 1.5 + 6.0 * count / max_edge_count

        fig.add_trace(
            go.Scatter3d(
                x=[x0, x1],
                y=[y0, y1],
                z=[0, 0],
                mode="lines",
                line=dict(color="rgba(114, 180, 154, 0.56)", width=width),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        edge_hover_x.append((x0 + x1) / 2)
        edge_hover_y.append((y0 + y1) / 2)
        edge_hover_z.append(0.0)
        edge_hover_text.append(
            f"<b>{provider} → {category}</b><br>"
            f"Transactions: {count:,}<br>"
            "Relationship: provider to category"
        )

    # Category → Repayment outcome edges
    for _, row in category_outcome.iterrows():
        category = row["Purchase_Category"]
        outcome = row["Repayment_Status"]
        count = int(row["transactions"])
        x0, y0 = category_pos[category]
        x1, y1 = outcome_pos[outcome]
        width = 1.5 + 6.0 * count / max_edge_count

        fig.add_trace(
            go.Scatter3d(
                x=[x0, x1],
                y=[y0, y1],
                z=[0, 0],
                mode="lines",
                line=dict(color="rgba(216, 211, 232, 0.52)", width=width),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        edge_hover_x.append((x0 + x1) / 2)
        edge_hover_y.append((y0 + y1) / 2)
        edge_hover_z.append(0.0)
        edge_hover_text.append(
            f"<b>{category} → {outcome}</b><br>"
            f"Transactions: {count:,}<br>"
            "Relationship: category to repayment outcome<br>"
            "Note: outcome count is pooled across providers."
        )

    # Edge hover markers
    if edge_hover_x:
        fig.add_trace(
            go.Scatter3d(
                x=edge_hover_x,
                y=edge_hover_y,
                z=edge_hover_z,
                mode="markers",
                marker=dict(size=7, color="white", opacity=0.02),
                text=edge_hover_text,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
        )

    # Provider and Category nodes
    for label, positions, color in [
        ("Provider", provider_pos, node_colors["Provider"]),
        ("Purchase category", category_pos, node_colors["Category"]),
    ]:
        names = list(positions.keys())
        if names:
            fig.add_trace(
                go.Scatter3d(
                    x=[positions[n][0] for n in names],
                    y=[positions[n][1] for n in names],
                    z=[0] * len(names),
                    mode="markers+text",
                    marker=dict(
                        size=13,
                        color=color,
                        line=dict(color="#EAF7FB", width=1.5),
                    ),
                    text=names,
                    textposition="middle center",
                    textfont=dict(size=10, color=THEME["text_primary"]),
                    hovertext=[f"<b>{label}: {n}</b>" for n in names],
                    hovertemplate="%{hovertext}<extra></extra>",
                    name=label,
                )
            )

    # Repayment outcome nodes
    outcome_labels = {
        "Paid On Time": "Paid<br>On Time",
        "Late Payment": "Late<br>Payment",
        "Defaulted": "Defaulted",
    }
    outcome_list = list(outcome_pos.keys())
    if outcome_list:
        fig.add_trace(
            go.Scatter3d(
                x=[outcome_pos[n][0] for n in outcome_list],
                y=[outcome_pos[n][1] for n in outcome_list],
                z=[0] * len(outcome_list),
                mode="markers+text",
                marker=dict(
                    size=14,
                    color=[node_colors[n] for n in outcome_list],
                    line=dict(color="#EAF7FB", width=1.5),
                ),
                text=[outcome_labels.get(n, n) for n in outcome_list],
                textposition="middle center",
                textfont=dict(size=10, color=THEME["text_primary"]),
                hovertext=[f"<b>Repayment outcome: {n}</b>" for n in outcome_list],
                hovertemplate="%{hovertext}<extra></extra>",
                name="Repayment outcome",
            )
        )

    _apply_common_layout(fig, height=600)
    fig.update_layout(
        margin=dict(l=0, r=0, t=30, b=0),
        legend=dict(
            orientation="h",
            y=1.06,
            x=0.02,
            font=dict(color=THEME["text_secondary"], size=11),
        ),
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                title="",
                tickvals=[0, 1, 2],
                ticktext=["PROVIDERS", "CATEGORIES", "OUTCOMES"],
                range=[-0.25, 2.25],
                showgrid=False,
                zeroline=False,
                tickfont=dict(color=THEME["text_secondary"], size=11),
            ),
            yaxis=dict(visible=False, range=[-1.35, 1.35]),
            zaxis=dict(visible=False, range=[-0.5, 0.5]),
            camera=dict(eye=dict(x=0.05, y=0.15, z=2.7)),
            aspectmode="manual",
            aspectratio=dict(x=2.2, y=1.4, z=0.45),
        ),
    )

    return _serialize_figure(fig)


def build_customer_risk_chart(df: pd.DataFrame) -> tuple[dict[str, Any], int]:
    """3D customer risk landscape matching app.py (sampled up to 2,500 rows)."""
    max_points = min(RISK_SAMPLE_MAX_POINTS, len(df))
    plot_df = (
        df.sample(max_points, random_state=RISK_SAMPLE_RANDOM_STATE)
        if len(df) > max_points
        else df.copy()
    )

    fig = px.scatter_3d(
        plot_df,
        x="Customer_Age",
        y="Annual_Income",
        z="Credit_Score",
        color="Repayment_Status",
        size="Purchase_Amount",
        size_max=10,
        hover_data=["BNPL_Provider", "Purchase_Category", "Purchase_Amount"],
        color_discrete_map=STATUS_COLORS,
        category_orders={"Repayment_Status": STATUS_ORDER},
        opacity=0.72,
    )
    _apply_common_layout(fig, height=620)
    fig.update_layout(
        margin=dict(l=0, r=0, t=24, b=0),
        legend=dict(
            title="",
            orientation="h",
            y=1.04,
            x=0.02,
            font=dict(color=THEME["text_secondary"], size=11),
        ),
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                title="Age",
                gridcolor=THEME["grid"],
                backgroundcolor="rgba(32, 35, 37, 0.45)",
                tickfont=dict(color=THEME["text_secondary"]),
                title_font=dict(color=THEME["text_primary"]),
            ),
            yaxis=dict(
                title="Annual income",
                gridcolor=THEME["grid"],
                backgroundcolor="rgba(32, 35, 37, 0.45)",
                tickfont=dict(color=THEME["text_secondary"]),
                title_font=dict(color=THEME["text_primary"]),
            ),
            zaxis=dict(
                title="Credit score",
                gridcolor=THEME["grid"],
                backgroundcolor="rgba(32, 35, 37, 0.45)",
                tickfont=dict(color=THEME["text_secondary"]),
                title_font=dict(color=THEME["text_primary"]),
            ),
        ),
    )
    return _serialize_figure(fig), int(len(plot_df))
