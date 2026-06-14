from __future__ import annotations

from typing import Any

import pandas as pd
import requests


EIA_BASE_URL = "https://api.eia.gov/v2"


def _parse_eia_date(value: Any) -> pd.Timestamp:
    text = str(value)
    if len(text) == 4 and text.isdigit():
        return pd.Timestamp(year=int(text), month=1, day=1)
    if len(text) == 6 and text.isdigit():
        return pd.Timestamp(year=int(text[:4]), month=int(text[4:]), day=1)
    return pd.to_datetime(text, errors="coerce")


def parse_eia_response(payload: dict[str, Any]) -> pd.DataFrame:
    rows = payload.get("response", {}).get("data") or payload.get("data") or []
    data = pd.DataFrame(rows)
    if data.empty:
        return pd.DataFrame(columns=["date", "value"])

    date_column = "period" if "period" in data.columns else "date"
    value_column = "value" if "value" in data.columns else data.columns[-1]
    data["date"] = data[date_column].apply(_parse_eia_date)
    data["value"] = pd.to_numeric(data[value_column], errors="coerce")
    data = data.dropna(subset=["date"])
    return data[["date", "value"]].sort_values("date").reset_index(drop=True)


def fetch_eia_series(
    series_id: str,
    api_key: str | None,
    start: str,
    route: str | None = None,
) -> pd.DataFrame:
    if not api_key:
        print(f"WARNING: EIA_API_KEY missing; skipping EIA series {series_id}.")
        return pd.DataFrame(columns=["date", "value"])

    try:
        if route and route != "seriesid":
            url = f"{EIA_BASE_URL}/{route.strip('/')}/data/"
            params = {"api_key": api_key, "start": start}
        else:
            url = f"{EIA_BASE_URL}/seriesid/{series_id}"
            params = {"api_key": api_key}

        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()
        data = parse_eia_response(response.json())
        start_date = pd.to_datetime(start)
        data = data[data["date"] >= start_date]
        if data.empty:
            print(f"WARNING: EIA series {series_id} returned no data after {start}.")
        return data.reset_index(drop=True)
    except Exception as exc:
        print(f"WARNING: EIA series {series_id} skipped: {exc}")
        return pd.DataFrame(columns=["date", "value"])


def fetch_eia_config_series(
    config: dict[str, Any],
    api_key: str | None,
    start: str,
) -> tuple[dict[str, pd.DataFrame], list[dict[str, str]]]:
    frames: dict[str, pd.DataFrame] = {}
    status_rows: list[dict[str, str]] = []
    for key, entry in (config.get("series") or {}).items():
        series_id = entry.get("series_id")
        route = entry.get("route")
        data = fetch_eia_series(series_id, api_key, start, route=route)
        status = "ok" if not data.empty else "missing"
        frames[key] = data
        status_rows.append(
            {
                "source": "EIA",
                "series_key": key,
                "series_id": series_id,
                "status": status,
                "message": "" if status == "ok" else "No data returned or source skipped",
            }
        )
    return frames, status_rows
