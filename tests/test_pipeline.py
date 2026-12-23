"""Unit tests for leakage-free features, inventory math, zero-demand guard, and closed-day flags."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.features import build_features
from src.inventory import calculate_inventory_metrics


def test_no_leakage_features() -> None:
    """Changing today's or tomorrow's qty must not alter lag_7 or rolling_mean_7 on the target date."""
    dates = pd.date_range("2024-01-01", periods=45, freq="D")
    base_df = pd.DataFrame(
        {
            "Date": dates,
            "DrugCode": ["SKU001"] * len(dates),
            "Unit": ["Tab"] * len(dates),
            "qty": [float(i % 10 + 1) for i in range(len(dates))],
            "is_closed": [0] * len(dates),
        }
    )

    perturbed_df = base_df.copy()
    target_date = pd.Timestamp("2024-02-10")
    next_date = pd.Timestamp("2024-02-11")
    perturbed_df.loc[perturbed_df["Date"] == target_date, "qty"] = 9999.0
    perturbed_df.loc[perturbed_df["Date"] == next_date, "qty"] = 8888.0

    feat_base = build_features(base_df, horizon=7)
    feat_pert = build_features(perturbed_df, horizon=7)

    row_base = feat_base.loc[feat_base["Date"] == target_date].iloc[0]
    row_pert = feat_pert.loc[feat_pert["Date"] == target_date].iloc[0]

    assert row_base["lag_7"] == row_pert["lag_7"]
    assert row_base["rolling_mean_7"] == row_pert["rolling_mean_7"]


def test_inventory_math() -> None:
    """Verify non-negative inventory outputs and all three stock status branches."""
    res_risk_zero = calculate_inventory_metrics(avg_daily_demand=10, demand_std=3, current_stock=0, lead_time_days=3)
    res_risk_neg = calculate_inventory_metrics(avg_daily_demand=10, demand_std=3, current_stock=-5, lead_time_days=3)
    res_reorder = calculate_inventory_metrics(avg_daily_demand=10, demand_std=3, current_stock=20, lead_time_days=3)
    res_safe = calculate_inventory_metrics(avg_daily_demand=10, demand_std=3, current_stock=100, lead_time_days=3)

    for res in (res_risk_zero, res_risk_neg, res_reorder, res_safe):
        assert res["safety_stock"] >= 0
        assert res["reorder_point"] >= 0
        assert res["suggested_order_qty"] >= 0

    assert res_risk_zero["status"] == "Risiko Habis"
    assert res_risk_neg["status"] == "Risiko Habis"
    assert res_reorder["status"] == "Perlu Pesan Ulang"
    assert res_safe["status"] == "Aman"


def test_zero_demand_guard() -> None:
    """days_of_inventory must return None when avg_daily_demand is zero."""
    res = calculate_inventory_metrics(avg_daily_demand=0, demand_std=0, current_stock=50)
    assert res["days_of_inventory"] is None


def test_closed_days_flag() -> None:
    """Verify the 7 closed dates in 2023-01-02..2025-12-31 have is_closed==1 and zero predictions."""
    expected_closed = {
        "2024-01-01",
        "2025-01-01",
        "2023-04-22",
        "2024-04-10",
        "2025-03-31",
        "2025-10-09",
        "2025-10-10",
    }

    daily_sales = pd.read_csv(ROOT / "data/processed/daily_sales_top_skus.csv")
    closed_rows = daily_sales[daily_sales["is_closed"] == 1]
    assert set(closed_rows["Date"].unique()) == expected_closed
    assert len(closed_rows) == 175

    test_preds = pd.read_csv(ROOT / "models/test_predictions.csv")
    closed_preds = test_preds[test_preds["is_closed"] == 1]
    assert (closed_preds["lgbm_pred"] == 0).all()
    assert (closed_preds["baseline_pred"] == 0).all()
