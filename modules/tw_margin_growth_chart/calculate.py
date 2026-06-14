from __future__ import annotations

import pandas as pd


GROWTH_COLUMNS = ("index_yoy", "index_qoq", "margin_roc")
MARGIN_ROC_COMPARE_COLUMNS = ("margin_roc_13w", "margin_roc_26w", "margin_roc_52w")
SUPPORTED_MARGIN_WINDOWS = (13, 26, 52)


def calculate_growth_metrics(data: pd.DataFrame) -> pd.DataFrame:
    required_columns = {"date", "taiex_close", "margin_balance"}
    missing_columns = required_columns - set(data.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Missing required columns: {missing}")

    result = data.copy()
    result["date"] = pd.to_datetime(result["date"])
    result = result.sort_values("date").reset_index(drop=True)
    result["taiex_close"] = pd.to_numeric(result["taiex_close"], errors="coerce")
    result["margin_balance"] = pd.to_numeric(result["margin_balance"], errors="coerce")

    result["index_yoy"] = (result["taiex_close"] / result["taiex_close"].shift(252) - 1) * 100
    result["index_qoq"] = (result["taiex_close"] / result["taiex_close"].shift(63) - 1) * 100
    result["margin_roc"] = (result["margin_balance"] / result["margin_balance"].shift(63) - 1) * 100

    return result


def make_weekly_dataframe(data: pd.DataFrame) -> pd.DataFrame:
    required_columns = {"date", "taiex_close", "margin_balance"}
    missing_columns = required_columns - set(data.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Missing required columns: {missing}")

    daily = data.copy()
    daily["date"] = pd.to_datetime(daily["date"])
    daily = daily.sort_values("date")
    daily["taiex_close"] = pd.to_numeric(daily["taiex_close"], errors="coerce")
    daily["margin_balance"] = pd.to_numeric(daily["margin_balance"], errors="coerce")

    weekly = daily.resample("W-FRI", on="date").last()
    weekly = weekly.dropna(subset=["taiex_close", "margin_balance"], how="any")
    weekly = weekly.rename(
        columns={
            "taiex_close": "weekly_taiex_close",
            "margin_balance": "weekly_margin_balance",
        }
    )
    weekly = weekly[["weekly_taiex_close", "weekly_margin_balance"]]
    weekly = weekly.reset_index()
    return weekly.sort_values("date").reset_index(drop=True)


def calculate_weekly_growth_metrics(
    data: pd.DataFrame,
    margin_window_weeks: int = 52,
) -> pd.DataFrame:
    if margin_window_weeks not in SUPPORTED_MARGIN_WINDOWS:
        supported = ", ".join(str(window) for window in SUPPORTED_MARGIN_WINDOWS)
        raise ValueError(f"margin_window_weeks must be one of: {supported}")

    required_columns = {"date", "weekly_taiex_close", "weekly_margin_balance"}
    missing_columns = required_columns - set(data.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Missing required columns: {missing}")

    result = data.copy()
    result["date"] = pd.to_datetime(result["date"])
    result = result.sort_values("date").reset_index(drop=True)
    result["weekly_taiex_close"] = pd.to_numeric(result["weekly_taiex_close"], errors="coerce")
    result["weekly_margin_balance"] = pd.to_numeric(
        result["weekly_margin_balance"], errors="coerce"
    )

    result["index_yoy"] = (
        result["weekly_taiex_close"] / result["weekly_taiex_close"].shift(52) - 1
    ) * 100
    result["index_qoq"] = (
        result["weekly_taiex_close"] / result["weekly_taiex_close"].shift(13) - 1
    ) * 100
    result["margin_roc_13w"] = (
        result["weekly_margin_balance"] / result["weekly_margin_balance"].shift(13) - 1
    ) * 100
    result["margin_roc_26w"] = (
        result["weekly_margin_balance"] / result["weekly_margin_balance"].shift(26) - 1
    ) * 100
    result["margin_roc_52w"] = (
        result["weekly_margin_balance"] / result["weekly_margin_balance"].shift(52) - 1
    ) * 100
    result["margin_roc"] = result[f"margin_roc_{margin_window_weeks}w"]

    return result


def smooth_growth_columns(
    data: pd.DataFrame,
    smooth_days: int | None = None,
    smooth_weeks: int | None = None,
) -> pd.DataFrame:
    window = smooth_weeks if smooth_weeks is not None else smooth_days
    if window is None:
        window = 1
    if window < 1:
        raise ValueError("smooth window must be 1 or greater")

    result = data.copy()
    if window == 1:
        return result

    for column in GROWTH_COLUMNS:
        if column in result.columns:
            result[column] = result[column].rolling(window=window, min_periods=1).mean()

    return result
