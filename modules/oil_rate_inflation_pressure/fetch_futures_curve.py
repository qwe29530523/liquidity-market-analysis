from __future__ import annotations

from typing import Any

import pandas as pd
import requests


EIA_FUTURES_URL = "https://api.eia.gov/v2/petroleum/pri/fut/data/"
EIA_FUTURES_SOURCE_NAME = "eia_nymex_futures_curve"
EIA_FUTURES_SOURCE_NOTE = (
    "EIA NYMEX futures data is historical/prototype only; current production-grade futures curve "
    "requires CME/ICE/broker/vendor data."
)
WTI_FUTURES_SERIES = {
    "wti_contract_1": "RCLC1",
    "wti_contract_2": "RCLC2",
    "wti_contract_3": "RCLC3",
    "wti_contract_4": "RCLC4",
}


def parse_eia_futures_response(payload: dict[str, Any]) -> pd.DataFrame:
    rows = payload.get("response", {}).get("data") or []
    data = pd.DataFrame(rows)
    if data.empty:
        return pd.DataFrame(columns=["date", "value"])

    data["date"] = pd.to_datetime(data["period"], errors="coerce")
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    data = data.dropna(subset=["date"])
    return data[["date", "value"]].sort_values("date").reset_index(drop=True)


def fetch_eia_wti_futures_contract(
    series_code: str,
    api_key: str | None,
    start: str,
) -> pd.DataFrame:
    if not api_key:
        print(f"WARNING: EIA_API_KEY missing; skipping WTI futures series {series_code}.")
        return pd.DataFrame(columns=["date", "value"])

    params = [
        ("api_key", api_key),
        ("frequency", "daily"),
        ("data[0]", "value"),
        ("facets[series][]", series_code),
        ("start", start),
        ("sort[0][column]", "period"),
        ("sort[0][direction]", "asc"),
        ("offset", "0"),
        ("length", "5000"),
    ]
    try:
        response = requests.get(EIA_FUTURES_URL, params=params, timeout=60)
        response.raise_for_status()
        data = parse_eia_futures_response(response.json())
        start_date = pd.to_datetime(start)
        data = data[data["date"] >= start_date]
        if data.empty:
            print(f"WARNING: EIA WTI futures series {series_code} returned no data after {start}.")
        return data.reset_index(drop=True)
    except Exception as exc:
        print(f"WARNING: EIA WTI futures series {series_code} skipped: {exc}")
        return pd.DataFrame(columns=["date", "value"])


def fetch_eia_wti_futures_curve(
    api_key: str | None,
    start: str,
) -> tuple[dict[str, pd.DataFrame], list[dict[str, str]]]:
    frames: dict[str, pd.DataFrame] = {}
    status_rows: list[dict[str, str]] = []
    for key, series_code in WTI_FUTURES_SERIES.items():
        data = fetch_eia_wti_futures_contract(series_code, api_key, start)
        status = "HISTORICAL_ONLY" if not data.empty else "missing"
        latest_available_date = (
            data["date"].max().strftime("%Y-%m-%d") if not data.empty else ""
        )
        frames[key] = data
        status_rows.append(
            {
                "source": "EIA_FUTURES",
                "source_name": EIA_FUTURES_SOURCE_NAME,
                "series_key": key,
                "series_id": series_code,
                "status": status,
                "normalized_status": status,
                "latest_available_date": latest_available_date,
                "current_week_available": "",
                "message": EIA_FUTURES_SOURCE_NOTE
                if status == "HISTORICAL_ONLY"
                else "No historical futures data returned; EIA futures are prototype only",
                "note": EIA_FUTURES_SOURCE_NOTE,
            }
        )
    return frames, status_rows
