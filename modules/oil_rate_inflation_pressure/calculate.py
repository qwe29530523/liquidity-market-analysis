from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd


EXPECTED_OUTPUT_COLUMNS = [
    "date",
    "wti_price",
    "brent_price",
    "wti_13w_roc",
    "wti_26w_roc",
    "wti_52w_roc",
    "brent_13w_roc",
    "brent_52w_roc",
    "wti_contract_1",
    "wti_contract_2",
    "wti_contract_3",
    "wti_contract_4",
    "wti_m1_m2",
    "wti_m2_m3",
    "wti_m1_m4",
    "wti_curve_state",
    "cpi_yoy",
    "core_cpi_yoy",
    "energy_cpi_yoy",
    "gasoline_cpi_yoy",
    "food_cpi_yoy",
    "shelter_cpi_yoy",
    "headline_core_gap",
    "breakeven_5y",
    "breakeven_10y",
    "breakeven_5y_13w_chg_bp",
    "breakeven_10y_13w_chg_bp",
    "nominal_10y",
    "real_10y",
    "fed_funds",
    "nominal_10y_13w_chg_bp",
    "real_10y_13w_chg_bp",
    "crude_inventory",
    "gasoline_inventory",
    "distillate_inventory",
    "refinery_utilization",
    "crude_production",
    "crude_exports",
    "spr_inventory",
    "oil_rate_mix",
]

CPI_INPUT_TO_OUTPUT = {
    "headline_cpi": "cpi_yoy",
    "core_cpi": "core_cpi_yoy",
    "energy_cpi": "energy_cpi_yoy",
    "gasoline_cpi": "gasoline_cpi_yoy",
    "food_cpi": "food_cpi_yoy",
    "shelter_cpi": "shelter_cpi_yoy",
}

WEEKLY_LAST_SERIES = [
    "wti_price",
    "brent_price",
    "breakeven_5y",
    "breakeven_10y",
    "nominal_10y",
    "real_10y",
    "crude_inventory",
    "gasoline_inventory",
    "distillate_inventory",
    "refinery_utilization",
    "crude_production",
    "crude_exports",
    "spr_inventory",
    "usd_proxy",
    "wti_contract_1",
    "wti_contract_2",
    "wti_contract_3",
    "wti_contract_4",
]


def _clean_series_frame(data: pd.DataFrame | None) -> pd.DataFrame:
    if data is None or data.empty:
        return pd.DataFrame(columns=["date", "value"])
    result = data.copy()
    result["date"] = pd.to_datetime(result["date"], errors="coerce")
    result["value"] = pd.to_numeric(result["value"], errors="coerce")
    result = result.dropna(subset=["date"])
    return result[["date", "value"]].sort_values("date").reset_index(drop=True)


def calculate_monthly_inflation_metrics(cpi_data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    monthly: pd.DataFrame | None = None
    for source_key, output_column in CPI_INPUT_TO_OUTPUT.items():
        frame = _clean_series_frame(cpi_data.get(source_key))
        if frame.empty:
            continue
        frame = frame.copy()
        frame["date"] = frame["date"].dt.to_period("M").dt.to_timestamp()
        frame = frame.drop_duplicates(subset=["date"], keep="last")
        frame[output_column] = (frame["value"] / frame["value"].shift(12) - 1) * 100
        piece = frame[["date", output_column]]
        monthly = piece if monthly is None else pd.merge(monthly, piece, on="date", how="outer")

    if monthly is None:
        monthly = pd.DataFrame(columns=["date", *CPI_INPUT_TO_OUTPUT.values()])

    monthly = monthly.sort_values("date").reset_index(drop=True)
    if "cpi_yoy" not in monthly.columns:
        monthly["cpi_yoy"] = np.nan
    if "core_cpi_yoy" not in monthly.columns:
        monthly["core_cpi_yoy"] = np.nan
    monthly["headline_core_gap"] = monthly["cpi_yoy"] - monthly["core_cpi_yoy"]
    return monthly


def _weekly_index(series_data: dict[str, pd.DataFrame], start: str) -> pd.DatetimeIndex:
    start_date = pd.to_datetime(start)
    dates = []
    for frame in series_data.values():
        clean = _clean_series_frame(frame)
        if not clean.empty:
            dates.append(clean["date"].max())
    end_date = max(dates) if dates else pd.Timestamp(date.today())
    if end_date < start_date:
        end_date = pd.Timestamp(date.today())
    return pd.date_range(start=start_date, end=end_date, freq="W-FRI")


def _resample_last_to_weekly(
    frame: pd.DataFrame | None,
    weekly_index: pd.DatetimeIndex,
    forward_fill: bool = False,
) -> pd.Series:
    clean = _clean_series_frame(frame)
    if clean.empty:
        return pd.Series(index=weekly_index, dtype="float64")
    weekly = clean.resample("W-FRI", on="date").last()["value"]
    weekly = weekly.reindex(weekly_index)
    if forward_fill:
        weekly = weekly.ffill()
    return weekly


def _monthly_metrics_to_weekly(
    monthly: pd.DataFrame,
    weekly_index: pd.DatetimeIndex,
) -> pd.DataFrame:
    result = pd.DataFrame(index=weekly_index)
    if monthly.empty:
        return result

    clean = monthly.copy()
    clean["date"] = pd.to_datetime(clean["date"], errors="coerce")
    clean = clean.dropna(subset=["date"]).set_index("date").sort_index()
    for column in clean.columns:
        result[column] = clean[column].reindex(weekly_index, method="ffill")
    return result


def _value(row: pd.Series, column: str) -> float:
    value = row.get(column, np.nan)
    return float(value) if pd.notna(value) else np.nan


def classify_oil_rate_mix(row: pd.Series) -> str:
    wti_52w = _value(row, "wti_52w_roc")
    wti_13w = _value(row, "wti_13w_roc")
    nominal_chg = _value(row, "nominal_10y_13w_chg_bp")
    breakeven_chg = _value(row, "breakeven_5y_13w_chg_bp")
    headline_core_gap = _value(row, "headline_core_gap")
    cpi_chg = _value(row, "cpi_yoy_chg")
    core_chg = _value(row, "core_cpi_yoy_chg")

    if wti_52w > 30 and nominal_chg > 25:
        return "COST_AND_RATE_PRESSURE"
    if wti_52w > 30 and headline_core_gap > 1 and breakeven_chg <= 0:
        return "SUPPLY_SHOCK_WITH_CONTAINED_EXPECTATION"
    if cpi_chg > 0 and core_chg > 0 and breakeven_chg > 25:
        return "BROAD_INFLATION_REPRICING"
    if wti_52w < -20 and breakeven_chg <= 0:
        return "DISINFLATION_SUPPORT"
    if wti_13w < -15 and nominal_chg < -25:
        return "GROWTH_SCARE"
    return "MIXED"


def classify_wti_curve_state(row: pd.Series) -> str:
    m1_m2 = row.get("wti_m1_m2", np.nan)
    m2_m3 = row.get("wti_m2_m3", np.nan)
    if pd.isna(m1_m2) or pd.isna(m2_m3):
        return "MISSING"
    if m1_m2 > 0 and m2_m3 > 0:
        return "BACKWARDATION"
    if m1_m2 < 0 and m2_m3 < 0:
        return "CONTANGO"
    if m1_m2 > 0 and m2_m3 <= 0:
        return "FRONT_TIGHT_BACK_LOOSE"
    if m1_m2 <= 0 and m2_m3 > 0:
        return "FRONT_LOOSE_BACK_TIGHT"
    return "MIXED"


def build_weekly_dataframe(series_data: dict[str, pd.DataFrame], start: str) -> pd.DataFrame:
    weekly_index = _weekly_index(series_data, start)
    weekly = pd.DataFrame(index=weekly_index)
    weekly.index.name = "date"

    for key in WEEKLY_LAST_SERIES:
        weekly[key] = _resample_last_to_weekly(series_data.get(key), weekly_index)

    weekly["fed_funds"] = _resample_last_to_weekly(
        series_data.get("fed_funds"),
        weekly_index,
        forward_fill=True,
    )

    cpi_inputs = {key: series_data.get(key) for key in CPI_INPUT_TO_OUTPUT}
    monthly_inflation = calculate_monthly_inflation_metrics(cpi_inputs)
    weekly = weekly.join(_monthly_metrics_to_weekly(monthly_inflation, weekly_index))

    weekly["wti_13w_roc"] = (weekly["wti_price"] / weekly["wti_price"].shift(13) - 1) * 100
    weekly["wti_26w_roc"] = (weekly["wti_price"] / weekly["wti_price"].shift(26) - 1) * 100
    weekly["wti_52w_roc"] = (weekly["wti_price"] / weekly["wti_price"].shift(52) - 1) * 100
    weekly["brent_13w_roc"] = (weekly["brent_price"] / weekly["brent_price"].shift(13) - 1) * 100
    weekly["brent_52w_roc"] = (weekly["brent_price"] / weekly["brent_price"].shift(52) - 1) * 100
    weekly["wti_m1_m2"] = weekly["wti_contract_1"] - weekly["wti_contract_2"]
    weekly["wti_m2_m3"] = weekly["wti_contract_2"] - weekly["wti_contract_3"]
    weekly["wti_m1_m4"] = weekly["wti_contract_1"] - weekly["wti_contract_4"]
    weekly["wti_curve_state"] = weekly.apply(classify_wti_curve_state, axis=1)

    weekly["breakeven_5y_13w_chg_bp"] = (
        weekly["breakeven_5y"] - weekly["breakeven_5y"].shift(13)
    ) * 100
    weekly["breakeven_10y_13w_chg_bp"] = (
        weekly["breakeven_10y"] - weekly["breakeven_10y"].shift(13)
    ) * 100
    weekly["nominal_10y_13w_chg_bp"] = (
        weekly["nominal_10y"] - weekly["nominal_10y"].shift(13)
    ) * 100
    weekly["real_10y_13w_chg_bp"] = (weekly["real_10y"] - weekly["real_10y"].shift(13)) * 100

    weekly["cpi_yoy_chg"] = weekly.get("cpi_yoy", pd.Series(index=weekly.index)).diff()
    weekly["core_cpi_yoy_chg"] = weekly.get("core_cpi_yoy", pd.Series(index=weekly.index)).diff()
    weekly["oil_rate_mix"] = weekly.apply(classify_oil_rate_mix, axis=1)

    weekly = weekly.reset_index()
    for column in EXPECTED_OUTPUT_COLUMNS:
        if column not in weekly.columns:
            weekly[column] = np.nan
    return weekly[EXPECTED_OUTPUT_COLUMNS]
