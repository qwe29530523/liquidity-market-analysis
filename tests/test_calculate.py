from pathlib import Path
import sys

import pandas as pd
import pytest


MODULE_DIR = Path(__file__).resolve().parents[1] / "modules" / "tw_margin_growth_chart"
sys.path.insert(0, str(MODULE_DIR))

from calculate import calculate_growth_metrics, smooth_growth_columns


def test_calculate_growth_metrics_uses_required_trading_day_shifts():
    source = pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=260, freq="B"),
            "taiex_close": [float(i) for i in range(1000, 1260)],
            "margin_balance": [float(i) for i in range(5000, 5260)],
        }
    )

    result = calculate_growth_metrics(source)

    assert pd.isna(result.loc[251, "index_yoy"])
    assert pd.isna(result.loc[62, "index_qoq"])
    assert pd.isna(result.loc[62, "margin_roc"])
    assert result.loc[252, "index_yoy"] == pytest.approx(
        (result.loc[252, "taiex_close"] / result.loc[0, "taiex_close"] - 1) * 100
    )
    assert result.loc[63, "index_qoq"] == pytest.approx(
        (result.loc[63, "taiex_close"] / result.loc[0, "taiex_close"] - 1) * 100
    )
    assert result.loc[63, "margin_roc"] == pytest.approx(
        (result.loc[63, "margin_balance"] / result.loc[0, "margin_balance"] - 1) * 100
    )


def test_smooth_growth_columns_only_smooths_metric_columns():
    source = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=3, freq="B"),
            "taiex_close": [10.0, 20.0, 30.0],
            "margin_balance": [100.0, 200.0, 300.0],
            "index_yoy": [1.0, 3.0, 5.0],
            "index_qoq": [10.0, 20.0, 30.0],
            "margin_roc": [100.0, 200.0, 300.0],
        }
    )

    result = smooth_growth_columns(source, smooth_days=2)

    assert result["index_yoy"].tolist() == [1.0, 2.0, 4.0]
    assert result["index_qoq"].tolist() == [10.0, 15.0, 25.0]
    assert result["margin_roc"].tolist() == [100.0, 150.0, 250.0]
    assert result["taiex_close"].tolist() == source["taiex_close"].tolist()
