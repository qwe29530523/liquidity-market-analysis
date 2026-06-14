from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any
import os

import pandas as pd

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - exercised only when dependency is missing
    def load_dotenv() -> None:
        print("WARNING: python-dotenv is not installed; .env was not loaded.")

try:
    import yaml
except ImportError:  # pragma: no cover - exercised only when dependency is missing
    yaml = None

from calculate import EXPECTED_OUTPUT_COLUMNS, build_weekly_dataframe
from fetch_bls import fetch_bls_config_series
from fetch_eia import fetch_eia_config_series
from fetch_fred import fetch_fred_series
from plot import plot_oil_rate_inflation_pressure


MODULE_DIR = Path(__file__).resolve().parent
ROOT_DIR = MODULE_DIR.parents[1]
CONFIG_PATH = ROOT_DIR / "configs" / "oil_rate_inflation_sources.yaml"
OUTPUT_DIR = MODULE_DIR / "output"
WEEKLY_CSV_PATH = OUTPUT_DIR / "oil_rate_inflation_weekly_data.csv"
CHART_PATH = OUTPUT_DIR / "oil_rate_inflation_pressure_chart.png"
SOURCE_STATUS_PATH = OUTPUT_DIR / "source_status.csv"


DEFAULT_CONFIG: dict[str, Any] = {
    "eia": {
        "series": {
            "wti_price": {"series_id": "PET.RWTC.D", "fallback_fred_series_id": "DCOILWTICO"},
            "brent_price": {"series_id": "PET.RBRTE.D", "fallback_fred_series_id": "DCOILBRENTEU"},
            "crude_inventory": {"series_id": "PET.WCESTUS1.W"},
            "gasoline_inventory": {"series_id": "PET.WGTSTUS1.W"},
            "distillate_inventory": {"series_id": "PET.WDISTUS1.W"},
            "refinery_utilization": {"series_id": "PET.WPULEUS3.W"},
            "crude_production": {"series_id": "PET.WCRFPUS2.W"},
            "crude_exports": {"series_id": "PET.WCREXUS2.W"},
            "spr_inventory": {"series_id": "PET.WCSSTUS1.W"},
        }
    },
    "bls": {
        "series": {
            "headline_cpi": {"series_id": "CUSR0000SA0"},
            "core_cpi": {"series_id": "CUSR0000SA0L1E"},
            "energy_cpi": {"series_id": "CUSR0000SA0E"},
            "gasoline_cpi": {"series_id": "CUSR0000SETB01"},
            "food_cpi": {"series_id": "CUSR0000SAF1"},
            "shelter_cpi": {"series_id": "CUSR0000SAH1"},
        }
    },
    "fred": {
        "series": {
            "breakeven_5y": {"series_id": "T5YIE"},
            "breakeven_10y": {"series_id": "T10YIE"},
            "nominal_10y": {"series_id": "DGS10"},
            "real_10y": {"series_id": "DFII10"},
            "fed_funds": {"series_id": "FEDFUNDS"},
            "usd_proxy": {"series_id": "DTWEXBGS", "fallback_series_id": "DTWEXAFEGS"},
        }
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build oil, rates, and inflation pressure chart.")
    parser.add_argument("--start", default="2010-01-01", help="Start date in YYYY-MM-DD format.")
    parser.add_argument("--freq", choices=["weekly"], default="weekly", help="Output frequency.")
    parser.add_argument("--oil-ymin", type=float, default=-100, help="Left oil axis minimum.")
    parser.add_argument("--oil-ymax", type=float, default=200, help="Left oil axis maximum.")
    parser.add_argument("--macro-ymin", type=float, default=-2, help="Right macro axis minimum.")
    parser.add_argument("--macro-ymax", type=float, default=12, help="Right macro axis maximum.")
    return parser.parse_args()


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    if yaml is None:
        print("WARNING: PyYAML is unavailable; using built-in oil/rate/inflation config.")
        return DEFAULT_CONFIG
    if not path.exists():
        print(f"WARNING: Config file missing at {path}; using built-in config.")
        return DEFAULT_CONFIG
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    return {**DEFAULT_CONFIG, **loaded}


def _status(
    source: str,
    series_key: str,
    series_id: str,
    status: str,
    message: str,
) -> dict[str, str]:
    return {
        "source": source,
        "series_key": series_key,
        "series_id": series_id,
        "status": status,
        "message": message,
    }


def _fetch_fred_config_series(
    config: dict[str, Any],
    api_key: str | None,
    start: str,
) -> tuple[dict[str, pd.DataFrame], list[dict[str, str]]]:
    frames: dict[str, pd.DataFrame] = {}
    statuses: list[dict[str, str]] = []
    for key, entry in (config.get("series") or {}).items():
        series_id = entry.get("series_id")
        data = fetch_fred_series(series_id, api_key, start)
        used_series_id = series_id
        source_status = "ok"
        message = ""
        fallback_id = entry.get("fallback_series_id")
        if data.empty and fallback_id:
            fallback = fetch_fred_series(fallback_id, api_key, start)
            if not fallback.empty:
                data = fallback
                used_series_id = fallback_id
                source_status = "fallback"
                message = f"Fallback used after {series_id} returned no data"
        if data.empty:
            source_status = "missing"
            message = "No data returned"
        frames[key] = data
        statuses.append(_status("FRED", key, used_series_id, source_status, message))
    return frames, statuses


def _apply_eia_oil_price_fallbacks(
    series_data: dict[str, pd.DataFrame],
    eia_config: dict[str, Any],
    fred_api_key: str | None,
    start: str,
    status_rows: list[dict[str, str]],
) -> None:
    for key in ("wti_price", "brent_price"):
        if key in series_data and not series_data[key].empty:
            continue
        fallback_id = (eia_config.get("series") or {}).get(key, {}).get("fallback_fred_series_id")
        if not fallback_id:
            continue
        data = fetch_fred_series(fallback_id, fred_api_key, start)
        if data.empty:
            status_rows.append(_status("FRED_FALLBACK", key, fallback_id, "missing", "Fallback failed"))
            continue
        series_data[key] = data
        status_rows.append(
            _status(
                "FRED_FALLBACK",
                key,
                fallback_id,
                "fallback",
                "Used public/FRED fallback for oil price series",
            )
        )


def fetch_all_series(
    config: dict[str, Any],
    start: str,
    eia_api_key: str | None,
    bls_api_key: str | None,
    fred_api_key: str | None,
) -> tuple[dict[str, pd.DataFrame], list[dict[str, str]]]:
    status_rows: list[dict[str, str]] = []
    if not eia_api_key:
        print("WARNING: EIA_API_KEY missing; EIA physical series may be skipped.")
    if not bls_api_key:
        print("WARNING: BLS_API_KEY missing; using public BLS API where possible.")
    if not fred_api_key:
        print("WARNING: FRED_API_KEY missing; using public FRED CSV fallback where possible.")

    series_data: dict[str, pd.DataFrame] = {}
    eia_frames, eia_status = fetch_eia_config_series(config.get("eia", {}), eia_api_key, start)
    series_data.update(eia_frames)
    status_rows.extend(eia_status)
    _apply_eia_oil_price_fallbacks(series_data, config.get("eia", {}), fred_api_key, start, status_rows)

    bls_frames, bls_status = fetch_bls_config_series(config.get("bls", {}), bls_api_key, start)
    series_data.update(bls_frames)
    status_rows.extend(bls_status)

    fred_frames, fred_status = _fetch_fred_config_series(config.get("fred", {}), fred_api_key, start)
    series_data.update(fred_frames)
    status_rows.extend(fred_status)
    return series_data, status_rows


def _write_weekly_csv(data: pd.DataFrame, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output = data.loc[:, EXPECTED_OUTPUT_COLUMNS].copy()
    output["date"] = pd.to_datetime(output["date"]).dt.strftime("%Y-%m-%d")
    output.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def _write_source_status(status_rows: list[dict[str, str]], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = pd.DataFrame(status_rows)
    if data.empty:
        data = pd.DataFrame(columns=["source", "series_key", "series_id", "status", "message"])
    data.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def _latest_complete_or_last(data: pd.DataFrame) -> pd.Series:
    if data.empty:
        return pd.Series(dtype="object")
    return data.iloc[-1]


def _format_float(value: object) -> str:
    if pd.isna(value):
        return "NaN"
    return f"{float(value):.2f}"


def run_pipeline(
    args: argparse.Namespace,
    output_dir: str | Path = OUTPUT_DIR,
    series_data: dict[str, pd.DataFrame] | None = None,
    source_status: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    if series_data is None:
        load_dotenv()
        config = load_config()
        series_data, source_status = fetch_all_series(
            config=config,
            start=args.start,
            eia_api_key=os.getenv("EIA_API_KEY"),
            bls_api_key=os.getenv("BLS_API_KEY"),
            fred_api_key=os.getenv("FRED_API_KEY"),
        )
    if source_status is None:
        source_status = []

    weekly = build_weekly_dataframe(series_data, start=args.start)
    weekly_csv = _write_weekly_csv(weekly, output / WEEKLY_CSV_PATH.name)
    chart = plot_oil_rate_inflation_pressure(
        weekly,
        output_path=output / CHART_PATH.name,
        oil_ymin=args.oil_ymin,
        oil_ymax=args.oil_ymax,
        macro_ymin=args.macro_ymin,
        macro_ymax=args.macro_ymax,
    )
    status_csv = _write_source_status(source_status, output / SOURCE_STATUS_PATH.name)
    output_files = sorted(path.name for path in output.iterdir() if path.is_file())
    missing_sources = [
        row
        for row in source_status
        if row.get("status") in {"missing", "skipped", "fallback"}
    ]
    latest = _latest_complete_or_last(weekly)

    summary = {
        "weekly_row_count": int(len(weekly)),
        "date_min": weekly["date"].min().strftime("%Y-%m-%d") if not weekly.empty else "",
        "date_max": weekly["date"].max().strftime("%Y-%m-%d") if not weekly.empty else "",
        "latest": latest,
        "weekly_csv": weekly_csv,
        "chart": chart,
        "source_status_csv": status_csv,
        "chart_exists": chart.exists(),
        "output_files": output_files,
        "missing_sources": missing_sources,
    }
    return summary


def print_summary(summary: dict[str, Any]) -> None:
    latest = summary["latest"]
    print(f"Weekly CSV row count: {summary['weekly_row_count']}")
    print(f"Date range: {summary['date_min']} to {summary['date_max']}")
    print(
        "Latest wti_price / wti_52w_roc: "
        f"{_format_float(latest.get('wti_price'))} / {_format_float(latest.get('wti_52w_roc'))}"
    )
    print(
        "Latest cpi_yoy / core_cpi_yoy / headline_core_gap: "
        f"{_format_float(latest.get('cpi_yoy'))} / "
        f"{_format_float(latest.get('core_cpi_yoy'))} / "
        f"{_format_float(latest.get('headline_core_gap'))}"
    )
    print(
        "Latest energy_cpi_yoy / gasoline_cpi_yoy / food_cpi_yoy / shelter_cpi_yoy: "
        f"{_format_float(latest.get('energy_cpi_yoy'))} / "
        f"{_format_float(latest.get('gasoline_cpi_yoy'))} / "
        f"{_format_float(latest.get('food_cpi_yoy'))} / "
        f"{_format_float(latest.get('shelter_cpi_yoy'))}"
    )
    print(
        "Latest breakeven_5y / breakeven_5y_13w_chg_bp: "
        f"{_format_float(latest.get('breakeven_5y'))} / "
        f"{_format_float(latest.get('breakeven_5y_13w_chg_bp'))}"
    )
    print(
        "Latest nominal_10y / real_10y: "
        f"{_format_float(latest.get('nominal_10y'))} / {_format_float(latest.get('real_10y'))}"
    )
    print(f"Latest oil_rate_mix: {latest.get('oil_rate_mix', '')}")
    print(f"Chart generated: {summary['chart_exists']}")
    print("Output files:")
    for file_name in summary["output_files"]:
        print(f"- {file_name}")
    print("Missing/skipped/fallback sources:")
    if not summary["missing_sources"]:
        print("- None")
    else:
        for row in summary["missing_sources"]:
            print(
                f"- {row.get('source')} {row.get('series_key')} "
                f"({row.get('series_id')}): {row.get('status')} {row.get('message')}"
            )


def main() -> None:
    args = parse_args()
    summary = run_pipeline(args)
    print_summary(summary)


if __name__ == "__main__":
    main()
