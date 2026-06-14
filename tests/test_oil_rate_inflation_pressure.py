from argparse import Namespace
import importlib
from pathlib import Path
import sys

import pandas as pd
import pytest


ROOT_DIR = Path(__file__).resolve().parents[1]
MODULE_DIR = ROOT_DIR / "modules" / "oil_rate_inflation_pressure"


def import_oil_module(module_name: str):
    for cached_name in (
        "calculate",
        "fetch_bls",
        "fetch_eia",
        "fetch_fred",
        "fetch_futures_curve",
        "main",
        "plot",
    ):
        sys.modules.pop(cached_name, None)
    sys.path.insert(0, str(MODULE_DIR))
    try:
        return importlib.import_module(module_name)
    finally:
        try:
            sys.path.remove(str(MODULE_DIR))
        except ValueError:
            pass


def test_fred_response_parser_handles_missing_dot_values():
    parse_fred_observations = import_oil_module("fetch_fred").parse_fred_observations

    payload = {
        "observations": [
            {"date": "2024-01-01", "value": "4.00"},
            {"date": "2024-01-02", "value": "."},
        ]
    }

    result = parse_fred_observations(payload)

    assert result["date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-01", "2024-01-02"]
    assert result.loc[0, "value"] == pytest.approx(4.0)
    assert pd.isna(result.loc[1, "value"])


def test_bls_response_parser_converts_monthly_periods():
    parse_bls_response = import_oil_module("fetch_bls").parse_bls_response

    payload = {
        "Results": {
            "series": [
                {
                    "seriesID": "CUSR0000SA0",
                    "data": [
                        {"year": "2024", "period": "M02", "value": "310.326"},
                        {"year": "2024", "period": "M01", "value": "309.685"},
                        {"year": "2024", "period": "M13", "value": "skip annual"},
                    ],
                }
            ]
        }
    }

    result = parse_bls_response(payload, "CUSR0000SA0")

    assert result["date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-01", "2024-02-01"]
    assert result["value"].tolist() == [309.685, 310.326]


def test_eia_response_parser_accepts_v2_seriesid_payload():
    parse_eia_response = import_oil_module("fetch_eia").parse_eia_response

    payload = {
        "response": {
            "data": [
                {"period": "2024-01-05", "value": "73.25"},
                {"period": "2024-01-12", "value": "74.50"},
            ]
        }
    }

    result = parse_eia_response(payload)

    assert result["date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-05", "2024-01-12"]
    assert result["value"].tolist() == [73.25, 74.5]


def test_cpi_yoy_and_headline_core_gap_are_calculated_monthly():
    calculate_monthly_inflation_metrics = import_oil_module(
        "calculate"
    ).calculate_monthly_inflation_metrics

    dates = pd.date_range("2023-01-01", periods=13, freq="MS")
    cpi_data = {
        "headline_cpi": pd.DataFrame({"date": dates, "value": [100 + i for i in range(13)]}),
        "core_cpi": pd.DataFrame({"date": dates, "value": [100 + (i * 0.5) for i in range(13)]}),
    }

    result = calculate_monthly_inflation_metrics(cpi_data)

    assert result.loc[12, "cpi_yoy"] == pytest.approx(12.0)
    assert result.loc[12, "core_cpi_yoy"] == pytest.approx(6.0)
    assert result.loc[12, "headline_core_gap"] == pytest.approx(6.0)


def test_weekly_metrics_include_oil_rates_breakeven_changes_and_mix():
    build_weekly_dataframe = import_oil_module("calculate").build_weekly_dataframe

    weekly_dates = pd.date_range("2023-01-06", periods=60, freq="W-FRI")
    monthly_dates = pd.date_range("2023-01-01", periods=14, freq="MS")
    series_data = {
        "wti_price": pd.DataFrame({"date": weekly_dates, "value": [50.0] * 52 + [80.0] * 8}),
        "breakeven_5y": pd.DataFrame({"date": weekly_dates, "value": [2.0] * 47 + [2.4] * 13}),
        "breakeven_10y": pd.DataFrame({"date": weekly_dates, "value": [2.1] * 47 + [2.3] * 13}),
        "nominal_10y": pd.DataFrame({"date": weekly_dates, "value": [4.0] * 47 + [4.4] * 13}),
        "real_10y": pd.DataFrame({"date": weekly_dates, "value": [1.0] * 47 + [1.2] * 13}),
        "headline_cpi": pd.DataFrame(
            {"date": monthly_dates, "value": [100 + i for i in range(len(monthly_dates))]}
        ),
        "core_cpi": pd.DataFrame(
            {"date": monthly_dates, "value": [100 + (i * 0.2) for i in range(len(monthly_dates))]}
        ),
    }

    result = build_weekly_dataframe(series_data, start="2023-01-01")
    latest = result.iloc[-1]

    assert latest["wti_52w_roc"] == pytest.approx(60.0)
    assert latest["breakeven_5y_13w_chg_bp"] == pytest.approx(40.0)
    assert latest["nominal_10y_13w_chg_bp"] == pytest.approx(40.0)
    assert latest["oil_rate_mix"] == "COST_AND_RATE_PRESSURE"


def test_wti_futures_curve_spreads_and_state_are_calculated():
    build_weekly_dataframe = import_oil_module("calculate").build_weekly_dataframe

    weekly_dates = pd.date_range("2024-01-05", periods=5, freq="W-FRI")
    series_data = {
        "wti_contract_1": pd.DataFrame({"date": weekly_dates, "value": [80, 81, 82, 83, 84]}),
        "wti_contract_2": pd.DataFrame({"date": weekly_dates, "value": [79, 80, 81, 82, 83]}),
        "wti_contract_3": pd.DataFrame({"date": weekly_dates, "value": [78, 79, 80, 81, 82]}),
        "wti_contract_4": pd.DataFrame({"date": weekly_dates, "value": [77, 78, 79, 80, 81]}),
    }

    result = build_weekly_dataframe(series_data, start="2024-01-01")
    latest = result.iloc[-1]

    assert latest["wti_m1_m2"] == pytest.approx(1.0)
    assert latest["wti_m2_m3"] == pytest.approx(1.0)
    assert latest["wti_m1_m4"] == pytest.approx(3.0)
    assert latest["wti_curve_state"] == "BACKWARDATION"


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"wti_m1_m2": 1, "wti_m2_m3": 1}, "BACKWARDATION"),
        ({"wti_m1_m2": -1, "wti_m2_m3": -1}, "CONTANGO"),
        ({"wti_m1_m2": 1, "wti_m2_m3": 0}, "FRONT_TIGHT_BACK_LOOSE"),
        ({"wti_m1_m2": 0, "wti_m2_m3": 1}, "FRONT_LOOSE_BACK_TIGHT"),
        ({"wti_m1_m2": 0, "wti_m2_m3": 0}, "MIXED"),
        ({"wti_m1_m2": 1}, "MISSING"),
    ],
)
def test_wti_curve_state_classification(values, expected):
    classify_wti_curve_state = import_oil_module("calculate").classify_wti_curve_state

    assert classify_wti_curve_state(pd.Series(values)) == expected


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        (
            {
                "wti_52w_roc": 35,
                "nominal_10y_13w_chg_bp": 30,
            },
            "COST_AND_RATE_PRESSURE",
        ),
        (
            {
                "wti_52w_roc": 35,
                "headline_core_gap": 1.5,
                "breakeven_5y_13w_chg_bp": -1,
            },
            "SUPPLY_SHOCK_WITH_CONTAINED_EXPECTATION",
        ),
        (
            {
                "cpi_yoy_chg": 0.2,
                "core_cpi_yoy_chg": 0.1,
                "breakeven_5y_13w_chg_bp": 30,
            },
            "BROAD_INFLATION_REPRICING",
        ),
        (
            {
                "wti_52w_roc": -25,
                "breakeven_5y_13w_chg_bp": 0,
            },
            "DISINFLATION_SUPPORT",
        ),
        (
            {
                "wti_13w_roc": -20,
                "nominal_10y_13w_chg_bp": -30,
            },
            "GROWTH_SCARE",
        ),
        ({"wti_52w_roc": 5}, "MIXED"),
    ],
)
def test_oil_rate_mix_classification(values, expected):
    classify_oil_rate_mix = import_oil_module("calculate").classify_oil_rate_mix

    assert classify_oil_rate_mix(pd.Series(values)) == expected


def test_main_pipeline_runs_with_mocked_data_without_network(tmp_path):
    run_pipeline = import_oil_module("main").run_pipeline

    weekly_dates = pd.date_range("2023-01-06", periods=60, freq="W-FRI")
    monthly_dates = pd.date_range("2023-01-01", periods=15, freq="MS")
    series_data = {
        "wti_price": pd.DataFrame({"date": weekly_dates, "value": [70 + i for i in range(60)]}),
        "brent_price": pd.DataFrame({"date": weekly_dates, "value": [75 + i for i in range(60)]}),
        "breakeven_5y": pd.DataFrame({"date": weekly_dates, "value": [2.0 + i * 0.01 for i in range(60)]}),
        "breakeven_10y": pd.DataFrame({"date": weekly_dates, "value": [2.1 + i * 0.01 for i in range(60)]}),
        "nominal_10y": pd.DataFrame({"date": weekly_dates, "value": [4.0 + i * 0.01 for i in range(60)]}),
        "real_10y": pd.DataFrame({"date": weekly_dates, "value": [1.0 + i * 0.01 for i in range(60)]}),
        "fed_funds": pd.DataFrame({"date": monthly_dates, "value": [5.0] * len(monthly_dates)}),
        "headline_cpi": pd.DataFrame({"date": monthly_dates, "value": [100 + i for i in range(len(monthly_dates))]}),
        "core_cpi": pd.DataFrame({"date": monthly_dates, "value": [100 + i * 0.5 for i in range(len(monthly_dates))]}),
    }
    args = Namespace(
        start="2023-01-01",
        freq="weekly",
        oil_ymin=-100,
        oil_ymax=200,
        macro_ymin=-2,
        macro_ymax=12,
    )

    summary = run_pipeline(
        args,
        output_dir=tmp_path,
        series_data=series_data,
        source_status=[{"source": "mock", "series_key": "all", "status": "ok", "message": ""}],
    )

    assert summary["weekly_row_count"] > 0
    assert (tmp_path / "oil_rate_inflation_weekly_data.csv").exists()
    assert (tmp_path / "oil_rate_inflation_pressure_chart.png").exists()
    assert (tmp_path / "wti_futures_curve_chart.png").exists()


def test_futures_curve_source_status_marks_eia_historical_only_when_current_week_missing():
    main_module = import_oil_module("main")

    weekly = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-03-22", "2024-03-29", "2024-04-05", "2026-06-12"]),
            "wti_contract_1": [81.0, 83.0, 86.91, pd.NA],
            "wti_contract_2": [80.5, 82.1, 86.10, pd.NA],
            "wti_contract_3": [79.8, 81.2, 85.20, pd.NA],
            "wti_contract_4": [78.9, 80.0, 84.24, pd.NA],
            "wti_curve_state": ["BACKWARDATION", "BACKWARDATION", "BACKWARDATION", "MISSING"],
        }
    )

    status = main_module._futures_curve_source_status(weekly)

    assert status["source_name"] == "eia_nymex_futures_curve"
    assert status["status"] == "HISTORICAL_ONLY"
    assert status["latest_available_date"] == "2024-04-05"
    assert status["current_week_available"] == "false"
    assert "historical/prototype only" in status["note"]


def test_wti_futures_curve_chart_writes_output(tmp_path):
    plot_wti_futures_curve = import_oil_module("plot").plot_wti_futures_curve

    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-05", periods=5, freq="W-FRI"),
            "wti_m1_m2": [1, 2, 3, 2, 1],
            "wti_m2_m3": [0.5, 1, 1.5, 1, 0.5],
            "wti_m1_m4": [2, 3, 4, 3, 2],
        }
    )
    output_path = tmp_path / "wti_futures_curve_chart.png"

    result = plot_wti_futures_curve(weekly, output_path)

    assert result == output_path
    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_env_file_is_ignored_by_git():
    import subprocess

    result = subprocess.run(
        ["git", "check-ignore", "-q", ".env"],
        cwd=ROOT_DIR,
        check=False,
    )

    assert result.returncode == 0
