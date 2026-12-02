import os
import json
import time
import numpy as np
import pandas as pd
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Load multi-table Indian e-commerce datasets
items = pd.read_csv("order_items.csv")
shipments = pd.read_csv("shipments.csv")
returns = pd.read_csv("returns.csv")
reviews = pd.read_csv("customer_reviews.csv")

# 2. Calculate delivery delay days
shipments["actual_date"] = pd.to_datetime(shipments["actual_delivery_date"])
shipments["expected_date"] = pd.to_datetime(shipments["expected_delivery_date"])
shipments["days_late"] = (shipments["actual_date"] - shipments["expected_date"]).dt.days.clip(lower=0).fillna(0)

# 3. Deduplicate returns & reviews to prevent row multiplication on joins
returns_clean = returns.groupby(["order_id", "product_id"], as_index=False).agg(
    return_reason=("return_reason", "first"),
    refund_amount=("refund_amount", "sum")
)
reviews_clean = reviews.sort_values("rating").drop_duplicates(["order_id", "product_id"])

# 4. Join relational tables into unified P&L dataset (228,138 line items)
df = (
    items.merge(
        shipments[["order_id", "warehouse_city", "delivery_city", "shipping_method", "days_late"]],
        on="order_id",
        how="inner"
    )
    .merge(returns_clean, on=["order_id", "product_id"], how="left")
    .merge(reviews_clean[["order_id", "product_id", "rating", "review_sentiment"]], on=["order_id", "product_id"], how="left")
)

df["refund_amount"] = df["refund_amount"].fillna(0)
df["return_reason"] = df["return_reason"].fillna("Not Returned")

# 5. Contractual SLA Late Penalty Model (10% for 1-3 days late; 20% for >3 days late)
df["sla_penalty"] = np.where(
    df["days_late"] == 0, 0,
    np.where(df["days_late"] <= 3, 0.10 * df["item_revenue"], 0.20 * df["item_revenue"])
)

# 6. True Net Contribution Profit
df["true_net_profit"] = df["profit"] - df["refund_amount"] - df["sla_penalty"]

# 7. Pydantic Schema for Guardrailed Gemini 5-Whys Root Cause Synthesis
class WarehouseRCAReport(BaseModel):
    warehouse_city: str = Field(description="Name of the dispatch warehouse city")
    headline_diagnosis: str = Field(description="1-sentence executive summary of why profit is leaking")
    five_whys: list[str] = Field(description="Exactly 5 sequential 'Why' statements tracing the root cause")
    primary_bottleneck: str = Field(description="Either 'Return Quality/Damage', 'Logistics SLA Delay', or 'Both'")
    recommended_action: str = Field(description="Concrete operational fix for the warehouse manager")
    estimated_quarterly_recovery_inr: float = Field(description="25% of the combined return refunds and SLA penalties")

def get_warehouse_evidence(city: str) -> dict:
    sub = df[df["warehouse_city"] == city].copy()
    returns_only = sub[sub["return_reason"] != "Not Returned"]
    top_returns = returns_only["return_reason"].value_counts().head(3).to_dict()

    ship_breakdown = (
        sub.groupby("shipping_method")
        .agg(
            orders=("order_item_id", "count"),
            avg_days_late=("days_late", "mean"),
            sla_penalty_inr=("sla_penalty", "sum")
        )
        .round(2)
        .to_dict(orient="index")
    )

    sub["total_leakage"] = sub["refund_amount"] + sub["sla_penalty"]
    worst_lanes = (
        sub.groupby("delivery_city")["total_leakage"]
        .sum()
        .sort_values(ascending=False)
        .head(3)
        .round(2)
        .to_dict()
    )

    return {
        "warehouse_city": city,
        "total_items": int(len(sub)),
        "base_profit_inr": round(float(sub["profit"].sum()), 2),
        "return_refunds_inr": round(float(sub["refund_amount"].sum()), 2),
        "sla_penalties_inr": round(float(sub["sla_penalty"].sum()), 2),
        "true_net_profit_inr": round(float(sub["true_net_profit"].sum()), 2),
        "top_return_reasons": top_returns,
        "shipping_method_performance": ship_breakdown,
        "worst_delivery_cities_by_loss_inr": worst_lanes,
        "customer_sentiment_counts": sub["review_sentiment"].value_counts().to_dict()
    }

if __name__ == "__main__":
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=20000)
    )
    all_reports = {}
    for city in df["warehouse_city"].unique():
        evidence = get_warehouse_evidence(city)
        prompt = f"""
        You are a Senior Operations & Financial Root-Cause Analyst.
        Analyze the verified warehouse performance metrics below and produce a structured 5-Whys Root Cause Report.
        Use ONLY the exact numbers provided in the evidence—do not invent figures.

        EVIDENCE:
        {json.dumps(evidence, indent=2)}
        """
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=WarehouseRCAReport,
            ),
        )
        report_data = json.loads(response.text)
        report_data["raw_metrics"] = evidence
        all_reports[city] = report_data
        time.sleep(2)

    with open("warehouse_rca_reports.json", "w") as f:
        json.dump(all_reports, f, indent=2)
