# Commercial Margin-Leakage & AI Root-Cause Investigator

**[Live Interactive Dashboard](https://margin-leakage-investigator-jcnemappuz4fs9ejym9azwx.streamlit.app/)**

## Executive Summary
An end-to-end commercial analytics and root-cause diagnostic tool built over **228,138 multi-table Indian e-commerce line items** (`orders`, `shipments`, `returns`, and `customer_reviews`). While all 7 dispatch warehouses appear profitable on gross product margin, deducting return refunds and contractual delivery SLA penalties reveals **₹2.55 Cr** in net profit erosion.

## Architecture & Key Design Choices
1. **Deterministic Financial Waterfall (`Python` / `Pandas`):** Reconciles Gross Revenue, Base Profit, Return Refunds, and tiered Delivery SLA Penalties (`10%` for 1–3 days late; `20%` for >3 days late) with zero LLM arithmetic.
2. **Guardrailed AI 5-Whys Diagnostics (`Gemini API` + `Pydantic`):** Synthesizes hub-level return drivers, shipping lane delays, and customer sentiment into schema-validated 5-Whys Root Cause reports.
3. **Interactive Executive Simulator (`Streamlit` + `Plotly`):** Pre-computes structured JSON outputs for sub-100ms dashboard rendering and real-time What-If margin recovery modeling.

## Key Findings (All 7 Dispatch Hubs)
- **Top Leakage Hub:** Mumbai (`-₹61.46 L` true net profit despite `₹3.29 Cr` base profit), driven heavily by Standard shipping delays (`₹1.03 Cr` in SLA penalties) and sizing/damage returns.
- **Recovery Lever:** A 30% reduction in SLA late penalties combined with a 20% reduction in return refunds restores positive net contribution margins across major hubs.
