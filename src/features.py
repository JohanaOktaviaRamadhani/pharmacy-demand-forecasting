"""Feature engineering pipeline without data leakage for daily pharmacy demand."""

from __future__ import annotations

import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "is_payday_window",
    "is_closed",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28",
    "rolling_std_28",
]


def build_features(df: pd.DataFrame, horizon: int = 7) -> pd.DataFrame:
    """Build calendar and leakage-safe historical demand features per DrugCode + Unit.

    Parameters
    ----------
    df:
        Daily sales DataFrame containing at least
        ``["Date", "DrugCode", "Unit", "qty", "is_closed"]``.
    horizon:
        Minimum forecast horizon in days used to shift historical features
        so no target-day or future information leaks into the features.
    """
    if horizon < 1:
        raise ValueError("horizon must be at least 1 day.")

    out = df.copy()
    out["Date"] = pd.to_datetime(out["Date"])
    out = out.sort_values(["DrugCode", "Unit", "Date"]).reset_index(drop=True)

    out["day_of_week"] = out["Date"].dt.dayofweek
    out["day_of_month"] = out["Date"].dt.day
    out["month"] = out["Date"].dt.month
    out["is_weekend"] = (out["day_of_week"] >= 5).astype(int)
    out["is_payday_window"] = ((out["day_of_month"] >= 25) | (out["day_of_month"] <= 5)).astype(int)
    out["is_closed"] = out["is_closed"].astype(int)

    grp = out.groupby(["DrugCode", "Unit"])["qty"]
    out["lag_7"] = grp.shift(horizon)
    out["lag_14"] = grp.shift(horizon + 7)
    out["lag_28"] = grp.shift(horizon + 21)
    out["rolling_mean_7"] = grp.transform(lambda s: s.shift(horizon).rolling(7).mean())
    out["rolling_mean_28"] = grp.transform(lambda s: s.shift(horizon).rolling(28).mean())
    out["rolling_std_28"] = grp.transform(lambda s: s.shift(horizon).rolling(28).std())

    out = out.dropna(subset=FEATURE_COLUMNS).reset_index(drop=True)
    return out
