from pathlib import Path
import sys

import pandas as pd
import pytest


MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))

from calculate import calculate_weekly_growth_metrics, make_weekly_dataframe, smooth_growth_columns


def test_make_weekly_dataframe_uses_last_valid_trading_day_when_friday_missing():
    source = pd.DataFrame(
        {
            "date": pd.to_datetime(
                [
                    "2024-01-02",
                    "2024-01-03",
                    "2024-01-04",
                    "2024-01-08",
                    "2024-01-12",
                ]
            ),
            "taiex_close": [10.0, 11.0, 12.0, 20.0, 22.0],
            "margin_balance": [100.0, 110.0, 120.0, 200.0, 220.0],
        }
    )

    result = make_weekly_dataframe(source)

    assert result["date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-05", "2024-01-12"]
    assert result["weekly_taiex_close"].tolist() == [12.0, 22.0]
    assert result["weekly_margin_balance"].tolist() == [120.0, 220.0]


def test_calculate_weekly_growth_metrics_uses_52_and_13_week_shifts():
    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2023-01-06", periods=60, freq="W-FRI"),
            "weekly_taiex_close": [float(i) for i in range(1000, 1060)],
            "weekly_margin_balance": [float(i) for i in range(5000, 5060)],
        }
    )

    result = calculate_weekly_growth_metrics(weekly)

    assert pd.isna(result.loc[51, "index_yoy"])
    assert pd.isna(result.loc[12, "index_qoq"])
    assert pd.isna(result.loc[51, "margin_roc"])
    assert result.loc[52, "index_yoy"] == pytest.approx(
        (result.loc[52, "weekly_taiex_close"] / result.loc[0, "weekly_taiex_close"] - 1) * 100
    )
    assert result.loc[13, "index_qoq"] == pytest.approx(
        (result.loc[13, "weekly_taiex_close"] / result.loc[0, "weekly_taiex_close"] - 1) * 100
    )
    assert result.loc[52, "margin_roc"] == pytest.approx(result.loc[52, "margin_roc_52w"])


def test_calculate_weekly_growth_metrics_adds_margin_roc_window_compare_columns():
    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2023-01-06", periods=60, freq="W-FRI"),
            "weekly_taiex_close": [float(i) for i in range(1000, 1060)],
            "weekly_margin_balance": [float(i) for i in range(5000, 5060)],
        }
    )

    result = calculate_weekly_growth_metrics(weekly)

    assert result.loc[13, "margin_roc_13w"] == pytest.approx(
        (result.loc[13, "weekly_margin_balance"] / result.loc[0, "weekly_margin_balance"] - 1)
        * 100
    )
    assert result.loc[26, "margin_roc_26w"] == pytest.approx(
        (result.loc[26, "weekly_margin_balance"] / result.loc[0, "weekly_margin_balance"] - 1)
        * 100
    )
    assert result.loc[52, "margin_roc_52w"] == pytest.approx(
        (result.loc[52, "weekly_margin_balance"] / result.loc[0, "weekly_margin_balance"] - 1)
        * 100
    )
    assert result.loc[52, "margin_roc"] == pytest.approx(result.loc[52, "margin_roc_52w"])


def test_calculate_weekly_growth_metrics_can_select_formal_margin_window():
    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2023-01-06", periods=60, freq="W-FRI"),
            "weekly_taiex_close": [float(i) for i in range(1000, 1060)],
            "weekly_margin_balance": [float(i) for i in range(5000, 5060)],
        }
    )

    result_13w = calculate_weekly_growth_metrics(weekly, margin_window_weeks=13)
    result_26w = calculate_weekly_growth_metrics(weekly, margin_window_weeks=26)
    result_52w = calculate_weekly_growth_metrics(weekly, margin_window_weeks=52)

    assert result_13w.loc[13, "margin_roc"] == pytest.approx(
        result_13w.loc[13, "margin_roc_13w"]
    )
    assert result_26w.loc[26, "margin_roc"] == pytest.approx(
        result_26w.loc[26, "margin_roc_26w"]
    )
    assert result_52w.loc[52, "margin_roc"] == pytest.approx(
        result_52w.loc[52, "margin_roc_52w"]
    )


def test_calculate_weekly_growth_metrics_rejects_unsupported_margin_window():
    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2023-01-06", periods=60, freq="W-FRI"),
            "weekly_taiex_close": [float(i) for i in range(1000, 1060)],
            "weekly_margin_balance": [float(i) for i in range(5000, 5060)],
        }
    )

    with pytest.raises(ValueError, match="margin_window_weeks"):
        calculate_weekly_growth_metrics(weekly, margin_window_weeks=39)


def test_smooth_growth_columns_accepts_week_parameter_name():
    source = pd.DataFrame(
        {
            "index_yoy": [1.0, 3.0, 5.0],
            "index_qoq": [10.0, 20.0, 30.0],
            "margin_roc": [100.0, 200.0, 300.0],
        }
    )

    result = smooth_growth_columns(source, smooth_weeks=2)

    assert result["index_yoy"].tolist() == [1.0, 2.0, 4.0]
    assert result["index_qoq"].tolist() == [10.0, 15.0, 25.0]
    assert result["margin_roc"].tolist() == [100.0, 150.0, 250.0]
