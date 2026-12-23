"""Feature engineering pipeline without data leakage for daily pharmacy demand."""

from __future__ import annotations

import numpy as np
import pandas as pd

EID_DATES: tuple[str, ...] = ("2023-04-22", "2024-04-10", "2025-03-31")

FEATURE_COLUMNS: list[str] = [
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "is_payday_window",
    "is_closed",
    "is_eid_window",
    "days_to_eid",
    "lag_7",
    "lag_14",
    "lag_21",
    "lag_28",
    "dow_mean_4w",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_28",
    "rolling_median_28",
    "rolling_std_28",
    "trend_ratio",
    "zero_rate_28",
]


def _nearest_eid_day_diff(dates: pd.Series) -> pd.Series:
    """Compute signed day difference to the nearest Eid date, clipped to [-30, 30]."""
    eid_ts = pd.to_datetime(list(EID_DATES))
    date_vals = dates.to_numpy(dtype="datetime64[D]")
    eid_vals = eid_ts.to_numpy(dtype="datetime64[D]")
    # Shape: (n_rows, n_eids) -> signed days (eid - date)
    diffs = (eid_vals[None, :] - date_vals[:, None]).astype(int)
    nearest_idx = np.argmin(np.abs(diffs), axis=1)
    nearest_diff = diffs[np.arange(len(dates)), nearest_idx]
    return pd.Series(nearest_diff, index=dates.index)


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

    nearest_eid_diff = _nearest_eid_day_diff(out["Date"])
    out["is_eid_window"] = (nearest_eid_diff.abs() <= 7).astype(int)
    out["days_to_eid"] = nearest_eid_diff.clip(-30, 30).astype(int)

    grp = out.groupby(["DrugCode", "Unit"])["qty"]
    out["lag_7"] = grp.shift(horizon)
    out["lag_14"] = grp.shift(horizon + 7)
    out["lag_21"] = grp.shift(horizon + 14)
    out["lag_28"] = grp.shift(horizon + 21)
    out["dow_mean_4w"] = out[["lag_7", "lag_14", "lag_21", "lag_28"]].mean(axis=1)

    out["rolling_mean_7"] = grp.transform(lambda s: s.shift(horizon).rolling(7).mean())
    out["rolling_mean_14"] = grp.transform(lambda s: s.shift(horizon).rolling(14).mean())
    out["rolling_mean_28"] = grp.transform(lambda s: s.shift(horizon).rolling(28).mean())
    out["rolling_median_28"] = grp.transform(lambda s: s.shift(horizon).rolling(28).median())
    out["rolling_std_28"] = grp.transform(lambda s: s.shift(horizon).rolling(28).std())
    out["trend_ratio"] = out["rolling_mean_7"] / (out["rolling_mean_28"] + 1.0)
    out["zero_rate_28"] = grp.transform(
        lambda s: s.shift(horizon).eq(0).where(s.shift(horizon).notna()).rolling(28).mean()
    )

    out = out.dropna(subset=FEATURE_COLUMNS).reset_index(drop=True)
    return out
