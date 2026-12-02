import json
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Commercial Margin-Leakage & AI RCA", layout="wide")

# 1. Load pre-computed warehouse reports (loads in <0.05 seconds)
@st.cache_data
def load_reports():
    with open("warehouse_rca_reports.json", "r") as f:
        return json.load(f)

reports = load_reports()
warehouses = list(reports.keys())

# Header
st.title("Commercial Margin-Leakage & AI Root-Cause Investigator")
st.caption("End-to-End P&L Waterfall Audit & Gemini AI 5-Whys Diagnostics across 228,138 Indian E-Commerce Line Items")

# Build Network-Wide Summary Table across all 7 hubs
summary_rows = []
for city, content in reports.items():
    m = content["raw_metrics"]
    summary_rows.append({
        "Dispatch Hub": city,
        "Line Items": m["total_items"],
        "Base Profit (₹ L)": round(m["base_profit_inr"] / 1e5, 2),
        "Return Refunds (₹ L)": round(m["return_refunds_inr"] / 1e5, 2),
        "SLA Penalties (₹ L)": round(m["sla_penalties_inr"] / 1e5, 2),
        "True Net Profit (₹ L)": round(m["true_net_profit_inr"] / 1e5, 2),
        "Primary Bottleneck": content["primary_bottleneck"]
    })

network_df = pd.DataFrame(summary_rows).sort_values("True Net Profit (₹ L)", ascending=True)

with st.expander("Network-Wide P&L Overview (All 7 Indian Dispatch Hubs — Total Net Loss: -₹255.09 L)", expanded=True):
    st.dataframe(network_df, use_container_width=True, hide_index=True)

st.divider()

# Sidebar Warehouse Selector (Crash-Safe) + What-If Simulator
st.sidebar.header("1. Select Dispatch Hub")
default_idx = warehouses.index("Mumbai") if "Mumbai" in warehouses else 0
selected_city = st.sidebar.selectbox("Warehouse City", warehouses, index=default_idx)

st.sidebar.divider()
st.sidebar.header("2. What-If Profit Recovery Simulator")
sla_reduction = st.sidebar.slider("Reduce SLA Late Penalties by (%)", 0, 100, 30)
return_reduction = st.sidebar.slider("Reduce Return Refunds by (%)", 0, 100, 20)

data = reports[selected_city]
metrics = data["raw_metrics"]

# Calculate simulated recovery
recovered_sla = metrics["sla_penalties_inr"] * (sla_reduction / 100.0)
recovered_returns = metrics["return_refunds_inr"] * (return_reduction / 100.0)
total_recovered = recovered_sla + recovered_returns
simulated_net_profit = metrics["true_net_profit_inr"] + total_recovered

# Top KPI Row for Selected Warehouse
st.subheader(f"Hub Deep-Dive: {selected_city}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Line Items Dispatched", f"{metrics['total_items']:,}")
c2.metric("Base Gross Profit", f"₹{metrics['base_profit_inr']/1e5:,.2f} L")
c3.metric(
    "Current True Net Profit",
    f"₹{metrics['true_net_profit_inr']/1e5:,.2f} L",
    delta=f"-₹{(metrics['return_refunds_inr']+metrics['sla_penalties_inr'])/1e5:,.2f} L Leakage",
    delta_color="inverse"
)
c4.metric(
    "Simulated Net Profit",
    f"₹{simulated_net_profit/1e5:,.2f} L",
    delta=f"+₹{total_recovered/1e5:,.2f} L Recovered"
)

st.divider()

# Row 2: Gross-to-Net Margin Waterfall + AI 5-Whys Diagnostic Card
col_left, col_right = st.columns([1.1, 1])

with col_left:
    st.subheader(f"{selected_city} — Gross-to-Net Profit Waterfall (INR)")
    fig_waterfall = go.Figure(go.Waterfall(
        orientation="v",
        measure=["relative", "relative", "relative", "total"],
        x=["Base Product Profit", "Return Refunds", "SLA Late Penalties", "True Net Profit"],
        y=[
            metrics["base_profit_inr"],
            -metrics["return_refunds_inr"],
            -metrics["sla_penalties_inr"],
            metrics["true_net_profit_inr"]
        ],
        text=[
            f"₹{metrics['base_profit_inr']/1e5:.1f}L",
            f"-₹{metrics['return_refunds_inr']/1e5:.1f}L",
            f"-₹{metrics['sla_penalties_inr']/1e5:.1f}L",
            f"₹{metrics['true_net_profit_inr']/1e5:.1f}L"
        ],
        textposition="outside",
        decreasing={"marker": {"color": "#EF553B"}},
        increasing={"marker": {"color": "#00CC96"}},
        totals={"marker": {"color": "#636EFA"}}
    ))
    fig_waterfall.update_layout(height=420, margin=dict(t=30, b=20))
    st.plotly_chart(fig_waterfall, use_container_width=True)

with col_right:
    st.subheader("Gemini AI 5-Whys Root-Cause Diagnosis")
    st.info(f"**Executive Diagnosis:** {data['headline_diagnosis']}")
    st.markdown(f"**Primary Bottleneck:** `{data['primary_bottleneck']}`")

    for idx, step in enumerate(data["five_whys"], 1):
        st.markdown(f"**{idx}.** {step}")

    st.success(f"**Recommended Action:** {data['recommended_action']}")

st.divider()

# Row 3: Shipping Method Penalties & Top Return Drivers
col_b1, col_b2 = st.columns(2)

with col_b1:
    st.subheader("SLA Penalties by Shipping Method (INR)")
    ship_df = pd.DataFrame.from_dict(metrics["shipping_method_performance"], orient="index").reset_index()
    ship_df.columns = ["Shipping Method", "Orders", "Avg Days Late", "SLA Penalty (INR)"]
    fig_ship = px.bar(
        ship_df.sort_values("SLA Penalty (INR)", ascending=False),
        x="Shipping Method",
        y="SLA Penalty (INR)",
        text_auto=".2s",
        color="Avg Days Late",
        color_continuous_scale="Reds"
    )
    fig_ship.update_layout(height=340)
    st.plotly_chart(fig_ship, use_container_width=True)

with col_b2:
    st.subheader("Worst Destination Cities by Total Loss (INR)")
    lane_df = pd.DataFrame(
        list(metrics["worst_delivery_cities_by_loss_inr"].items()),
        columns=["Destination City", "Combined Leakage (INR)"]
    )
    fig_lane = px.bar(
        lane_df,
        x="Combined Leakage (INR)",
        y="Destination City",
        orientation="h",
        text_auto=".2s",
        color_discrete_sequence=["#EF553B"]
    )
    fig_lane.update_layout(height=340, yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_lane, use_container_width=True)
