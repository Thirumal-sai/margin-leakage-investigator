# Commercial Margin-Leakage & AI Root-Cause Investigator

**[Live Interactive Dashboard](https://margin-leakage-investigator-jcnemappuz4fs9ejym9azwx.streamlit.app/)**

![Dashboard Preview](dashboard_preview.png)

## Executive Summary
An end-to-end commercial analytics and root-cause diagnostic pipeline built across **228,138 multi-table Indian e-commerce line items** (`order_items`, `shipments`, `returns`, and `customer_reviews`). Across all 7 dispatch hubs, **₹17.75 Cr in gross product profit** is eroded by **₹20.30 Cr in total post-dispatch leakage** (`₹10.44 Cr` in return refunds + `₹9.86 Cr` in contractual delivery SLA penalties), flipping every single hub into a combined **-₹2.55 Cr net loss**.

---

## System Architecture & Engineering Decisions
1. **Deterministic Financial Reconciliation (`pipeline_and_rca.py` — Python / Pandas):**
   - Deduplicates relational return and review logs before joining to prevent row multiplication and revenue double-counting.
   - Computes exact Gross-to-Net P&L waterfalls across 7 Indian dispatch hubs with zero LLM arithmetic.
2. **Guardrailed AI 5-Whys Diagnostics (`Gemini API` + `Pydantic`):**
   - Extracts verified hub-level operational metrics (top return reasons, shipping-method SLA delays, worst destination lanes, and customer sentiment) and feeds them into Gemini (`gemini-3.5-flash-lite`) under a strict **Pydantic** schema (`WarehouseRCAReport`).
   - Enforces structured 5-Whys root-cause synthesis grounded strictly in pre-computed Python figures to eliminate numerical hallucinations.
3. **Sub-100ms Dashboard & Simulator (`app.py` — Streamlit + Plotly):**
   - Pre-computes structured JSON outputs (`warehouse_rca_reports.json`) for instant dashboard rendering, network-wide hub benchmarking, and real-time **What-If margin recovery modeling**.

---

## Network-Wide P&L Findings (All 7 Dispatch Hubs)

| Dispatch Hub | Line Items | Base Profit (₹ L) | Return Refunds (₹ L) | SLA Penalties (₹ L) | True Net Profit (₹ L) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Mumbai** | 42,921 | ₹329.16 L | ₹209.84 L | ₹180.78 L | **-₹61.46 L** |
| **Delhi-NCR (Gurugram)** | 58,700 | ₹466.13 L | ₹255.56 L | ₹259.27 L | **-₹48.69 L** |
| **Ahmedabad** | 34,338 | ₹271.40 L | ₹164.03 L | ₹152.59 L | **-₹45.23 L** |
| **Hyderabad** | 27,405 | ₹206.93 L | ₹125.75 L | ₹112.96 L | **-₹31.78 L** |
| **Chennai** | 28,794 | ₹226.86 L | ₹126.00 L | ₹127.61 L | **-₹26.74 L** |
| **Bengaluru** | 18,124 | ₹137.81 L | ₹85.61 L | ₹75.40 L | **-₹23.20 L** |
| **Kolkata** | 17,856 | ₹136.67 L | ₹77.69 L | ₹76.97 L | **-₹17.98 L** |

- **Total P&L Path:** ₹17.75 Cr gross profit minus ₹20.30 Cr total leakage (₹10.44 Cr return refunds + ₹9.86 Cr SLA penalties) results in a **-₹2.55 Cr net loss** across all 7 hubs.
- **Primary Penalty Driver:** **Standard shipping** is the largest SLA penalty source in every single dispatch hub, accounting for **53%–60%** of each hub's total SLA penalties.
- **Top Leakage Hub:** Mumbai (`-₹61.46 L` net profit despite `₹329.16 L` base profit), driven heavily by Standard shipping delays (`₹102.52 L` in SLA penalties) and sizing/damage returns.
- **Simulator Benchmark:** Reducing SLA late penalties by **30%** and return refunds by **20%** flips **all 7 hubs** from net losses into positive net profit.

---

## Methodology, Assumptions & Limitations
- **Benchmark Dataset:** Modeled on the 100,000-order Indian E-Commerce relational benchmark dataset (`228,138` line items) simulating multi-hub Indian retail operations.
- **Contractual SLA Penalty Rule:** Tiered late-delivery penalty modeled at **10% of item revenue** for deliveries 1–3 days past expected date, and **20% of item revenue** beyond 3 days late.
- **Scope Boundary:** Financial calculations are 100% deterministic in Python; the LLM layer is restricted strictly to qualitative root-cause synthesis over verified aggregations.
