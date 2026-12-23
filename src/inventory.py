"""Inventory optimization metrics and location-aware stock snapshot utilities."""

from __future__ import annotations

import math

import pandas as pd

VALID_LOCATIONS = ("Total Gabungan", "Apotek", "Gudang Obat 1")
STATUS_PRIORITY = {"Risiko Habis": 0, "Perlu Pesan Ulang": 1, "Aman": 2}


def calculate_inventory_metrics(
    avg_daily_demand: float,
    demand_std: float,
    current_stock: float,
    lead_time_days: int | float = 3,
    service_level_z: float = 1.65,
    cover_days: int | float = 7,
) -> dict[str, float | int | str | None]:
    """Calculate safety stock, reorder point, DOI, suggested order qty, and stock status."""
    avg_demand = max(0.0, 0.0 if pd.isna(avg_daily_demand) else float(avg_daily_demand))
    std_val = max(0.0, 0.0 if pd.isna(demand_std) else float(demand_std))
    stock_val = 0.0 if pd.isna(current_stock) else float(current_stock)
    lead_time = max(0.0, float(lead_time_days))
    z_val = max(0.0, float(service_level_z))
    cover = max(0.0, float(cover_days))

    safety_stock = z_val * std_val * math.sqrt(lead_time)
    reorder_point = (avg_demand * lead_time) + safety_stock
    days_of_inventory = (stock_val / avg_demand) if avg_demand > 0 else None
    suggested_order_qty = max(0, math.ceil(reorder_point - stock_val + (avg_demand * cover)))

    if stock_val < 0 or stock_val <= safety_stock:
        status = "Risiko Habis"
    elif stock_val <= reorder_point:
        status = "Perlu Pesan Ulang"
    else:
        status = "Aman"

    return {
        "current_stock": round(stock_val, 2),
        "safety_stock": round(safety_stock, 2),
        "reorder_point": round(reorder_point, 2),
        "days_of_inventory": round(days_of_inventory, 2) if days_of_inventory is not None else None,
        "suggested_order_qty": int(suggested_order_qty),
        "status": status,
    }


def build_inventory_snapshot(
    daily_stock_df: pd.DataFrame,
    daily_sales_df: pd.DataFrame,
    location: str = "Total Gabungan",
    lead_time_days: int | float = 3,
    service_level_z: float = 1.65,
    cover_days: int | float = 7,
) -> pd.DataFrame:
    """Build a prioritized stock snapshot table for all Top 25 SKUs at a given location."""
    if location not in VALID_LOCATIONS:
        raise ValueError(f"location harus salah satu dari {VALID_LOCATIONS}, bukan '{location}'.")

    sales = daily_sales_df.copy()
    sales["Date"] = pd.to_datetime(sales["Date"])
    open_sales = sales[sales["is_closed"] == 0]
    last_28_dates = sorted(open_sales["Date"].unique())[-28:]

    demand_stats = (
        open_sales[open_sales["Date"].isin(last_28_dates)]
        .groupby(["DrugCode", "DrugName", "Unit"], as_index=False)
        .agg(
            avg_daily_demand=("qty", "mean"),
            demand_std=("qty", "std"),
        )
    )
    demand_stats["demand_std"] = demand_stats["demand_std"].fillna(0.0)

    stock = daily_stock_df.copy()
    stock["Date"] = pd.to_datetime(stock["Date"])
    latest_date = stock["Date"].max()
    latest_stock = stock[stock["Date"] == latest_date].copy()
    latest_stock["RemainingStock"] = latest_stock["RemainingStock"].fillna(0.0)

    if location == "Total Gabungan":
        loc_stock = (
            latest_stock.groupby(["DrugCode", "Unit"], as_index=False)["RemainingStock"]
            .sum()
            .rename(columns={"RemainingStock": "current_stock"})
        )
    else:
        loc_stock = (
            latest_stock[latest_stock["Warehouse"] == location]
            .groupby(["DrugCode", "Unit"], as_index=False)["RemainingStock"]
            .sum()
            .rename(columns={"RemainingStock": "current_stock"})
        )

    merged = demand_stats.merge(loc_stock, on=["DrugCode", "Unit"], how="left")
    merged["current_stock"] = merged["current_stock"].fillna(0.0)

    rows = []
    for rec in merged.to_dict("records"):
        metrics = calculate_inventory_metrics(
            avg_daily_demand=rec["avg_daily_demand"],
            demand_std=rec["demand_std"],
            current_stock=rec["current_stock"],
            lead_time_days=lead_time_days,
            service_level_z=service_level_z,
            cover_days=cover_days,
        )
        rows.append(
            {
                "DrugCode": rec["DrugCode"],
                "DrugName": rec["DrugName"],
                "Unit": rec["Unit"],
                "Location": location,
                "avg_daily_demand": round(float(rec["avg_daily_demand"]), 2),
                "demand_std": round(float(rec["demand_std"]), 2),
                **metrics,
            }
        )

    snapshot = pd.DataFrame(rows)
    snapshot["_prio"] = snapshot["status"].map(STATUS_PRIORITY)
    snapshot["_doi_sort"] = snapshot["days_of_inventory"].fillna(float("inf"))
    snapshot = (
        snapshot.sort_values(["_prio", "_doi_sort", "suggested_order_qty"], ascending=[True, True, False])
        .drop(columns=["_prio", "_doi_sort"])
        .reset_index(drop=True)
    )
    return snapshot
