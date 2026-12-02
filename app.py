import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="BNPL Insight Lab",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------- Styling ----------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }
.stApp { background: radial-gradient(circle at 85% 0%, #18354b 0%, #0b1420 42%, #080e17 100%); color: #eef4f7; }
.block-container { padding-top: 2rem; max-width: 1500px; }
h1,h2,h3 { color: #f3f7fa !important; letter-spacing: -0.04em; }
[data-testid="stMetric"] { background: linear-gradient(145deg, rgba(27,48,65,.94), rgba(15,28,40,.94)); border: 1px solid rgba(117,190,190,.20); padding: 18px 20px; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,.12); }
[data-testid="stMetricLabel"] { color: #9fb5c2 !important; }
[data-testid="stMetricValue"] { color: #f2f7fa !important; }
div[data-testid="stSidebar"] { background: #0c1722; border-right: 1px solid #233949; }
div[data-testid="stTabs"] button { color: #c8d7df; }
.hero { padding: 28px 30px; border: 1px solid rgba(119,204,193,.25); border-radius: 22px; background: linear-gradient(110deg, rgba(19,52,66,.96), rgba(16,31,46,.82)); margin-bottom: 20px; }
.kicker { color: #7fe0ce; font-family: 'DM Mono', monospace; letter-spacing: .16em; font-size: 11px; text-transform: uppercase; }
.hero-title { font-size: 38px; font-weight: 800; line-height: 1.12; margin: 8px 0; color: #f5fbff; }
.hero-sub { color: #b6cbd5; font-size: 14px; max-width: 780px; }
.panel { border: 1px solid rgba(132,173,190,.18); background: rgba(15,29,42,.72); border-radius: 18px; padding: 18px 20px; }
.small-note { color: #9bb0bd; font-size: 12px; }
div[data-testid="stDataFrame"] { border: 1px solid #263d4d; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    possible = [
        os.path.join(os.path.dirname(__file__), "data", "cleaned_bnpl.csv"),
        os.path.join(os.path.dirname(__file__), "cleaned_bnpl.csv")
    ]
    for path in possible:
        if os.path.exists(path):
            return pd.read_csv(path)
    return None

df_all = load_data()
if df_all is None:
    st.error("Processed dataset not found. Run the final export cell in notebooks/BNPL_Insight_Lab.ipynb or place cleaned_bnpl.csv inside the data folder.")
    st.stop()

required = ["Customer_Age", "Annual_Income", "Credit_Score", "Purchase_Category", "BNPL_Provider", "Purchase_Amount", "Repayment_Status"]
missing = [c for c in required if c not in df_all.columns]
if missing:
    st.error(f"Dataset is missing required columns: {missing}")
    st.stop()

status_colors = {"Paid On Time": "#4DD4AC", "Late Payment": "#F4C46A", "Defaulted": "#FF7185"}
money = lambda x: f"${x:,.0f}"

# ---------------------------- Sidebar filters ----------------------------
st.sidebar.markdown("## ◈ Control room")
st.sidebar.caption("Filter the transaction universe")
providers = sorted(df_all["BNPL_Provider"].dropna().unique().tolist())
categories = sorted(df_all["Purchase_Category"].dropna().unique().tolist())
statuses = ["Paid On Time", "Late Payment", "Defaulted"]
selected_providers = st.sidebar.multiselect("BNPL provider", providers, default=providers)
selected_categories = st.sidebar.multiselect("Purchase category", categories, default=categories)
selected_statuses = st.sidebar.multiselect("Repayment outcome", statuses, default=statuses)
age_min, age_max = int(df_all["Customer_Age"].min()), int(df_all["Customer_Age"].max())
age_range = st.sidebar.slider("Customer age", age_min, age_max, (age_min, age_max))
amount_max = int(df_all["Purchase_Amount"].quantile(.99))
amount_range = st.sidebar.slider("Purchase amount", 0, max(amount_max, 1), (0, max(amount_max, 1)))

df = df_all[
    df_all["BNPL_Provider"].isin(selected_providers)
    & df_all["Purchase_Category"].isin(selected_categories)
    & df_all["Repayment_Status"].isin(selected_statuses)
    & df_all["Customer_Age"].between(age_range[0], age_range[1])
    & df_all["Purchase_Amount"].between(amount_range[0], amount_range[1])
].copy()

st.sidebar.markdown("---")
st.sidebar.markdown("<div class='small-note'>Insight Lab · BNPL transaction intelligence<br>Exploratory analysis, not a credit decision system.</div>", unsafe_allow_html=True)

# ---------------------------- Header ----------------------------
st.markdown("""
<div class="hero">
  <div class="kicker">TRANSACTION INTELLIGENCE / PORTFOLIO EDITION</div>
  <div class="hero-title">BNPL Insight Lab <span style="color:#7fe0ce">◈</span></div>
  <div class="hero-sub">Explore repayment behaviour, customer segments and provider relationships across a Buy Now, Pay Later transaction dataset. Use the filters to investigate patterns and move from portfolio-level signals to individual transaction clusters.</div>
</div>
""", unsafe_allow_html=True)

if df.empty:
    st.warning("No transactions match the selected filters. Widen your filters to continue.")
    st.stop()

# ---------------------------- KPI row ----------------------------
total = len(df)
default_rate = (df["Repayment_Status"] == "Defaulted").mean() * 100
late_rate = (df["Repayment_Status"] == "Late Payment").mean() * 100
on_time_rate = (df["Repayment_Status"] == "Paid On Time").mean() * 100
avg_amount = df["Purchase_Amount"].mean()
spend = df["Purchase_Amount"].sum()

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Transactions", f"{total:,}", help="Filtered transaction count")
k2.metric("Default rate", f"{default_rate:.2f}%")
k3.metric("Late payment", f"{late_rate:.2f}%")
k4.metric("Paid on time", f"{on_time_rate:.2f}%")
k5.metric("Total purchase value", money(spend))

st.markdown("<div class='small-note'>Rates are calculated within the currently filtered transactions. Dataset is observational; patterns do not establish causation.</div>", unsafe_allow_html=True)
st.markdown("")

tab_overview, tab_network, tab_segments, tab_data = st.tabs(["◈ Overview", "◎ 3D Relationship Network", "⌁ Customer Risk Landscape", "▤ Explore Data"])

with tab_overview:
    left, right = st.columns([1.05, 1])
    with left:
        st.markdown("### Repayment mix")
        counts = df["Repayment_Status"].value_counts().reindex(statuses).fillna(0).reset_index()
        counts.columns = ["Repayment outcome", "Transactions"]
        fig = px.pie(counts, names="Repayment outcome", values="Transactions", hole=.68,
                     color="Repayment outcome", color_discrete_map=status_colors)
        fig.update_traces(textposition="outside", textinfo="percent+label", marker=dict(line=dict(color="#0b1420", width=3)))
        fig.update_layout(height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#dce8ed", showlegend=False, margin=dict(t=20,b=10,l=10,r=10),
                          annotations=[dict(text=f"{total:,}<br><sup>transactions</sup>", x=.5,y=.5,showarrow=False,font=dict(size=18,color="#f2f7fa"))])
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("### Provider performance")
        mix = pd.crosstab(df["BNPL_Provider"], df["Repayment_Status"], normalize="index") * 100
        mix = mix.reindex(columns=statuses, fill_value=0).reset_index().melt(id_vars="BNPL_Provider", var_name="Outcome", value_name="Share")
        fig = px.bar(mix, x="BNPL_Provider", y="Share", color="Outcome", barmode="stack",
                     color_discrete_map=status_colors, text_auto=".1f")
        fig.update_layout(height=360, yaxis_title="Share of provider transactions (%)", xaxis_title="",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#dce8ed", legend_title="", margin=dict(t=20,b=10,l=10,r=10))
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(gridcolor="rgba(180,210,220,.12)")
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns([1,1])
    with left:
        st.markdown("### Category economics")
        cat = df.groupby("Purchase_Category", as_index=False).agg(
            Transactions=("Transaction_ID","count"), Total_Spend=("Purchase_Amount","sum")
        ).sort_values("Total_Spend", ascending=True)
        fig = px.bar(cat, x="Total_Spend", y="Purchase_Category", orientation="h",
                     color="Total_Spend", color_continuous_scale=["#24536a","#61d4c2"])
        fig.update_layout(height=350, coloraxis_showscale=False, xaxis_title="Total purchase value",
                          yaxis_title="", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#dce8ed", margin=dict(t=10,b=10,l=10,r=10))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("### Credit score and default")
        credit_edges = [0,450,550,600,650,700,750,850]
        credit_labels = ["≤450","451–550","551–600","601–650","651–700","701–750","751–850"]
        df["Credit_Band"] = pd.cut(df["Credit_Score"], bins=credit_edges, labels=credit_labels, include_lowest=True)
        credit = df.assign(Default=(df["Repayment_Status"]=="Defaulted").astype(int)).groupby("Credit_Band", observed=False)["Default"].mean().mul(100).reset_index(name="Default rate")
        fig = px.line(credit, x="Credit_Band", y="Default rate", markers=True)
        fig.update_traces(line_color="#FF7185", marker_size=9, line_width=3)
        fig.update_layout(height=350, xaxis_title="Credit score band", yaxis_title="Default rate (%)",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#dce8ed", margin=dict(t=10,b=10,l=10,r=10))
        fig.update_yaxes(gridcolor="rgba(180,210,220,.12)")
        st.plotly_chart(fig, use_container_width=True)

with tab_network:
    st.markdown("### Provider → category → repayment outcome")
    st.markdown(
        "<div class='small-note'>Read this graph from left to right. "
        "Blue nodes are BNPL providers, purple nodes are purchase categories, "
        "and coloured nodes are repayment outcomes. Each line represents observed "
        "transactions; thicker lines mean more transactions. Hover over a line for its count.</div>",
        unsafe_allow_html=True
    )

    # Aggregate the two relationship types separately.
    provider_category = (
        df.groupby(["BNPL_Provider", "Purchase_Category"])
        .size().reset_index(name="transactions")
    )
    category_outcome = (
        df.groupby(["Purchase_Category", "Repayment_Status"])
        .size().reset_index(name="transactions")
    )

    provider_names = sorted(df["BNPL_Provider"].dropna().unique().tolist())
    category_names = sorted(df["Purchase_Category"].dropna().unique().tolist())
    outcome_names = [s for s in statuses if s in df["Repayment_Status"].unique()]

    # Fixed x-coordinates create three clear vertical layers.
    # The y-coordinate spaces nodes evenly within each layer.
    def layer_positions(names, x_value):
        if len(names) == 1:
            y_values = [0.0]
        else:
            y_values = np.linspace(1.0, -1.0, len(names))
        return {name: (x_value, float(y)) for name, y in zip(names, y_values)}

    provider_pos = layer_positions(provider_names, 0)
    category_pos = layer_positions(category_names, 1)
    outcome_pos = layer_positions(outcome_names, 2)

    node_colors = {
        "Provider": "#55B9D2",
        "Category": "#A78BFA",
        "Paid On Time": "#4DD4AC",
        "Late Payment": "#F4C46A",
        "Defaulted": "#FF7185",
    }

    fig = go.Figure()
    all_edge_counts = (
        provider_category["transactions"].tolist()
        + category_outcome["transactions"].tolist()
    )
    max_edge_count = max(all_edge_counts) if all_edge_counts else 1

    # Draw provider -> category connections.
    edge_hover_x, edge_hover_y, edge_hover_z, edge_hover_text = [], [], [], []
    for _, row in provider_category.iterrows():
        provider = row["BNPL_Provider"]
        category = row["Purchase_Category"]
        count = int(row["transactions"])
        x0, y0 = provider_pos[provider]
        x1, y1 = category_pos[category]
        width = 1.5 + 6.0 * count / max_edge_count

        fig.add_trace(go.Scatter3d(
            x=[x0, x1], y=[y0, y1], z=[0, 0],
            mode="lines",
            line=dict(color="rgba(91,185,210,0.62)", width=width),
            hoverinfo="skip",
            showlegend=False
        ))
        edge_hover_x.append((x0 + x1) / 2)
        edge_hover_y.append((y0 + y1) / 2)
        edge_hover_z.append(0)
        edge_hover_text.append(
            f"<b>{provider} → {category}</b><br>"
            f"Transactions: {count:,}<br>"
            "Relationship: provider to category"
        )

    # Draw category -> repayment outcome connections.
    for _, row in category_outcome.iterrows():
        category = row["Purchase_Category"]
        outcome = row["Repayment_Status"]
        count = int(row["transactions"])
        x0, y0 = category_pos[category]
        x1, y1 = outcome_pos[outcome]
        width = 1.5 + 6.0 * count / max_edge_count

        fig.add_trace(go.Scatter3d(
            x=[x0, x1], y=[y0, y1], z=[0, 0],
            mode="lines",
            line=dict(color="rgba(167,139,250,0.62)", width=width),
            hoverinfo="skip",
            showlegend=False
        ))
        edge_hover_x.append((x0 + x1) / 2)
        edge_hover_y.append((y0 + y1) / 2)
        edge_hover_z.append(0)
        edge_hover_text.append(
            f"<b>{category} → {outcome}</b><br>"
            f"Transactions: {count:,}<br>"
            "Relationship: category to repayment outcome<br>"
            "Note: outcome count is pooled across providers."
        )

    # Invisible hover targets make each connection easy to inspect.
    fig.add_trace(go.Scatter3d(
        x=edge_hover_x, y=edge_hover_y, z=edge_hover_z,
        mode="markers",
        marker=dict(size=7, color="white", opacity=0.015),
        text=edge_hover_text,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False
    ))

    # Add nodes as three clearly separated layers.
    node_groups = [
        ("Provider", provider_pos, node_colors["Provider"]),
        ("Purchase category", category_pos, node_colors["Category"]),
    ]
    for label, positions, color in node_groups:
        names = list(positions.keys())
        fig.add_trace(go.Scatter3d(
            x=[positions[n][0] for n in names],
            y=[positions[n][1] for n in names],
            z=[0] * len(names),
            mode="markers+text",
            marker=dict(size=13, color=color, line=dict(color="#EAF7FB", width=1.5)),
            text=names,
            textposition="middle center",
            textfont=dict(size=10, color="#F4F8FA"),
            hovertext=[f"<b>{label}: {n}</b>" for n in names],
            hovertemplate="%{hovertext}<extra></extra>",
            name=label
        ))

    outcome_labels = {
        "Paid On Time": "Paid<br>On Time",
        "Late Payment": "Late<br>Payment",
        "Defaulted": "Defaulted"
    }
    outcome_list = list(outcome_pos.keys())
    fig.add_trace(go.Scatter3d(
        x=[outcome_pos[n][0] for n in outcome_list],
        y=[outcome_pos[n][1] for n in outcome_list],
        z=[0] * len(outcome_list),
        mode="markers+text",
        marker=dict(
            size=14,
            color=[node_colors[n] for n in outcome_list],
            line=dict(color="#EAF7FB", width=1.5)
        ),
        text=[outcome_labels.get(n, n) for n in outcome_list],
        textposition="middle center",
        textfont=dict(size=10, color="#F4F8FA"),
        hovertext=[f"<b>Repayment outcome: {n}</b>" for n in outcome_list],
        hovertemplate="%{hovertext}<extra></extra>",
        name="Repayment outcome"
    ))

    fig.update_layout(
        height=650,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#DCE8ED",
        margin=dict(l=0, r=0, t=35, b=0),
        legend=dict(orientation="h", y=1.08),
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                title="", tickvals=[0, 1, 2],
                ticktext=["PROVIDERS", "CATEGORIES", "OUTCOMES"],
                range=[-0.25, 2.25], showgrid=False, zeroline=False
            ),
            yaxis=dict(visible=False, range=[-1.35, 1.35]),
            zaxis=dict(visible=False, range=[-0.5, 0.5]),
            camera=dict(eye=dict(x=0.05, y=0.15, z=2.7)),
            aspectmode="manual",
            aspectratio=dict(x=2.2, y=1.4, z=0.45)
        )
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True})
    st.caption(
        "How to read: start at a provider on the left, follow a line to a category "
        "in the middle, then follow a line to an outcome on the right. "
        "The second set of links is aggregated across all providers. "
        "This is an observational summary, not evidence of causation."
    )

    with st.expander("See the exact connection counts"):
        left_counts, right_counts = st.columns(2)
        with left_counts:
            st.markdown("**Provider → category**")
            st.dataframe(
                provider_category.sort_values("transactions", ascending=False),
                use_container_width=True,
                hide_index=True
            )
        with right_counts:
            st.markdown("**Category → repayment outcome**")
            st.dataframe(
                category_outcome.sort_values("transactions", ascending=False),
                use_container_width=True,
                hide_index=True
            )

with tab_segments:
    st.markdown("### 3D customer risk landscape")
    st.markdown("<div class='small-note'>Each dot is a transaction. Axes show customer age, annual income and credit score. Colour represents repayment outcome; marker size represents purchase amount (capped for readability).</div>", unsafe_allow_html=True)
    max_points = min(2500, len(df))
    plot_df = df.sample(max_points, random_state=42) if len(df) > max_points else df.copy()
    fig = px.scatter_3d(plot_df, x="Customer_Age", y="Annual_Income", z="Credit_Score",
        color="Repayment_Status", size="Purchase_Amount", size_max=10,
        hover_data=["BNPL_Provider","Purchase_Category","Purchase_Amount"],
        color_discrete_map=status_colors, opacity=.72)
    fig.update_layout(height=700, paper_bgcolor="rgba(0,0,0,0)", font_color="#dce8ed",
        margin=dict(l=0,r=0,t=25,b=0),
        scene=dict(bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Age",gridcolor="rgba(180,210,220,.15)"),
            yaxis=dict(title="Annual income",gridcolor="rgba(180,210,220,.15)"),
            zaxis=dict(title="Credit score",gridcolor="rgba(180,210,220,.15)")))
    st.plotly_chart(fig,use_container_width=True)
    st.caption(f"Showing {len(plot_df):,} sampled transactions to keep the interactive 3D chart responsive. Filters apply before sampling.")

with tab_data:
    st.markdown("### Filtered transaction records")
    show_cols = ["Transaction_ID","Customer_Age","Gender","Annual_Income","Credit_Score",
                 "Purchase_Category","BNPL_Provider","Purchase_Amount","Repayment_Status"]
    st.dataframe(df[show_cols].head(2000), use_container_width=True, height=480)
    st.caption("The table displays up to 2,000 matching rows. Download the full filtered selection below.")
    csv = df[show_cols].to_csv(index=False).encode("utf-8")
    st.download_button("↓ Download filtered transactions (CSV)", data=csv,
                       file_name="bnpl_filtered_transactions.csv", mime="text/csv")

st.markdown("---")
st.markdown("<div class='small-note'>BNPL Insight Lab · Built with Python, Pandas, Streamlit, Plotly and NetworkX · Portfolio demonstration only</div>", unsafe_allow_html=True)
