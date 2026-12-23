"""Training and honest time-based evaluation pipeline (v2) for pharmacy demand forecasting."""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

SPLIT_DATE = "2025-01-01"
CATEGORICAL_COLS = ["DrugCode", "Unit"]
EXCLUDE_COLS = {"Date", "DrugName", "qty", "revenue"}
L1_PARAMS = {
    "objective": "regression_l1",
    "n_estimators": 400,
    "learning_rate": 0.03,
    "num_leaves": 20,
    "min_child_samples": 30,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": 42,
    "verbosity": -1,
}


def calculate_metrics(y_true: pd.Series | np.ndarray, y_pred: pd.Series | np.ndarray) -> dict[str, float]:
    """Return MAE, RMSE, and WAPE (%) for non-negative demand predictions."""
    y_true_arr = np.asarray(y_true, dtype=float)
    y_pred_arr = np.asarray(y_pred, dtype=float)
    mae = float(mean_absolute_error(y_true_arr, y_pred_arr))
    rmse = float(np.sqrt(mean_squared_error(y_true_arr, y_pred_arr)))
    denom = float(np.sum(y_true_arr))
    wape = float(np.sum(np.abs(y_true_arr - y_pred_arr)) / denom * 100) if denom > 0 else float("nan")
    return {"MAE": mae, "RMSE": rmse, "WAPE": wape}


def train_and_evaluate(
    features_path: Path | str = Path("data/processed/features_top_skus.csv"),
    models_dir: Path | str = Path("models"),
    split_date: str = SPLIT_DATE,
) -> tuple[pd.DataFrame, dict]:
    """Run time-based split, baseline vs LightGBM L1/Ensemble evaluation, and artifact export."""
    df = pd.read_csv(features_path, parse_dates=["Date"])
    for col in CATEGORICAL_COLS:
        df[col] = df[col].astype("category")

    train_df = df[df["Date"] < split_date].sort_values(["Date", "DrugCode", "Unit"]).reset_index(drop=True)
    test_df = df[df["Date"] >= split_date].sort_values(["Date", "DrugCode", "Unit"]).reset_index(drop=True)

    test_df["pred_ma28"] = np.where(test_df["is_closed"] == 1, 0.0, test_df["rolling_mean_28"])
    test_df["pred_dow_4w"] = np.where(test_df["is_closed"] == 1, 0.0, test_df["dow_mean_4w"])

    feature_cols = [c for c in train_df.columns if c not in EXCLUDE_COLS]
    model_l1 = lgb.LGBMRegressor(**L1_PARAMS)
    model_l1.fit(train_df[feature_cols], train_df["qty"], categorical_feature=CATEGORICAL_COLS)

    test_df["pred_lgbm_l1"] = np.where(
        test_df["is_closed"] == 1, 0.0, np.clip(model_l1.predict(test_df[feature_cols]), 0, None)
    )
    test_df["pred_ensemble"] = np.where(
        test_df["is_closed"] == 1, 0.0, 0.5 * test_df["pred_ma28"] + 0.5 * test_df["pred_lgbm_l1"]
    )

    open_test = test_df[test_df["is_closed"] == 0]
    daily_cmp = (
        pd.DataFrame(
            [
                {"Model": "Moving Average 28 (Baseline)", **calculate_metrics(open_test["qty"], open_test["pred_ma28"])},
                {"Model": "DOW Mean 4W (Baseline)", **calculate_metrics(open_test["qty"], open_test["pred_dow_4w"])},
                {"Model": "LightGBM L1", **calculate_metrics(open_test["qty"], open_test["pred_lgbm_l1"])},
                {
                    "Model": "Ensemble (0.5 MA28 + 0.5 LightGBM L1)",
                    **calculate_metrics(open_test["qty"], open_test["pred_ensemble"]),
                },
            ]
        )
        .sort_values("WAPE")
        .reset_index(drop=True)
    )

    weekly_df = (
        open_test.assign(week_idx=(open_test["Date"] - open_test["Date"].min()).dt.days // 7)
        .groupby(["DrugCode", "Unit", "week_idx"], observed=True, as_index=False)[
            ["qty", "pred_ma28", "pred_lgbm_l1", "pred_ensemble"]
        ]
        .sum()
    )
    weekly_cmp = (
        pd.DataFrame(
            [
                {"Model": "Moving Average 28 (Baseline)", **calculate_metrics(weekly_df["qty"], weekly_df["pred_ma28"])},
                {"Model": "LightGBM L1", **calculate_metrics(weekly_df["qty"], weekly_df["pred_lgbm_l1"])},
                {
                    "Model": "Ensemble (0.5 MA28 + 0.5 LightGBM L1)",
                    **calculate_metrics(weekly_df["qty"], weekly_df["pred_ensemble"]),
                },
            ]
        )
        .sort_values("WAPE")
        .reset_index(drop=True)
    )

    winning_name = str(daily_cmp.iloc[0]["Model"])
    win_col = "pred_ensemble" if winning_name.startswith("Ensemble") else "pred_lgbm_l1"

    per_sku_rows = []
    for (drug_code, unit, drug_name), grp in open_test.groupby(["DrugCode", "Unit", "DrugName"], observed=True):
        for m_name, p_col in [("Moving Average 28 (rolling_mean_28)", "pred_ma28"), (winning_name, win_col)]:
            per_sku_rows.append(
                {
                    "scope": "per_sku",
                    "DrugCode": drug_code,
                    "Unit": unit,
                    "DrugName": drug_name,
                    "Model": m_name,
                    **calculate_metrics(grp["qty"], grp[p_col]),
                }
            )
    overall_rows = [
        {"scope": "overall", "DrugCode": "ALL", "Unit": "ALL", "DrugName": "ALL", **r}
        for r in daily_cmp.to_dict("records")
    ]

    out_dir = Path(models_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "lgbm_model.pkl", "wb") as f:
        pickle.dump(model_l1, f)
    pd.DataFrame(overall_rows + per_sku_rows).to_csv(out_dir / "model_metrics.csv", index=False)

    test_df[["Date", "DrugCode", "DrugName", "Unit", "qty", "pred_ma28", win_col, "is_closed"]].rename(
        columns={"qty": "actual_qty", "pred_ma28": "baseline_pred", win_col: "lgbm_pred"}
    ).to_csv(out_dir / "test_predictions.csv", index=False)

    metadata = {
        "split_date": split_date,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "feature_cols": feature_cols,
        "categorical_features": CATEGORICAL_COLS,
        "best_lgbm": "LightGBM L1",
        "lgbm_params": L1_PARAMS,
        "winning_model": winning_name,
        "overall_daily_metrics": daily_cmp.round(4).to_dict("records"),
        "overall_weekly_metrics": weekly_cmp.round(4).to_dict("records"),
    }
    (out_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return daily_cmp, metadata


if __name__ == "__main__":
    summary, _ = train_and_evaluate()
    print(summary.round(4).to_string(index=False))
