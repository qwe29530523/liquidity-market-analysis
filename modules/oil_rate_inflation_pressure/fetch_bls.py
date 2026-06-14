from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import requests


BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def parse_bls_response(payload: dict[str, Any], series_id: str) -> pd.DataFrame:
    series_rows = payload.get("Results", {}).get("series", [])
    selected = None
    for series in series_rows:
        if series.get("seriesID") == series_id:
            selected = series
            break
    if selected is None and series_rows:
        selected = series_rows[0]
    if not selected:
        return pd.DataFrame(columns=["date", "value"])

    parsed_rows = []
    for row in selected.get("data", []):
        period = row.get("period", "")
        if not period.startswith("M") or period == "M13":
            continue
        try:
            month = int(period[1:])
            parsed_rows.append(
                {
                    "date": pd.Timestamp(year=int(row["year"]), month=month, day=1),
                    "value": pd.to_numeric(row.get("value"), errors="coerce"),
                }
            )
        except Exception:
            continue

    data = pd.DataFrame(parsed_rows)
    if data.empty:
        return pd.DataFrame(columns=["date", "value"])
    return data[["date", "value"]].sort_values("date").reset_index(drop=True)


def _year_chunks(start_year: int, end_year: int, chunk_size: int = 10) -> list[tuple[int, int]]:
    chunks = []
    current = start_year
    while current <= end_year:
        chunk_end = min(current + chunk_size - 1, end_year)
        chunks.append((current, chunk_end))
        current = chunk_end + 1
    return chunks


def fetch_bls_series(
    series_id: str,
    api_key: str | None,
    start: str,
    end: str | None = None,
) -> pd.DataFrame:
    start_date = pd.to_datetime(start)
    end_date = pd.to_datetime(end) if end else pd.Timestamp(date.today())
    frames = []

    for start_year, end_year in _year_chunks(start_date.year, end_date.year):
        payload: dict[str, Any] = {
            "seriesid": [series_id],
            "startyear": str(start_year),
            "endyear": str(end_year),
        }
        if api_key:
            payload["registrationKey"] = api_key
        else:
            print(f"WARNING: BLS_API_KEY missing; using public BLS API for {series_id}.")

        try:
            response = requests.post(BLS_API_URL, json=payload, timeout=60)
            response.raise_for_status()
            body = response.json()
            if body.get("status") != "REQUEST_SUCCEEDED":
                print(f"WARNING: BLS series {series_id} chunk {start_year}-{end_year} skipped: {body.get('message')}")
                continue
            parsed = parse_bls_response(body, series_id)
            frames.append(parsed)
        except Exception as exc:
            print(f"WARNING: BLS series {series_id} chunk {start_year}-{end_year} skipped: {exc}")

    if not frames:
        return pd.DataFrame(columns=["date", "value"])

    data = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["date"], keep="last")
    data = data[(data["date"] >= start_date) & (data["date"] <= end_date)]
    if data.empty:
        print(f"WARNING: BLS series {series_id} returned no data after {start}.")
    return data.sort_values("date").reset_index(drop=True)


def fetch_bls_config_series(
    config: dict[str, Any],
    api_key: str | None,
    start: str,
    end: str | None = None,
) -> tuple[dict[str, pd.DataFrame], list[dict[str, str]]]:
    frames: dict[str, pd.DataFrame] = {}
    status_rows: list[dict[str, str]] = []
    for key, entry in (config.get("series") or {}).items():
        series_id = entry.get("series_id")
        data = fetch_bls_series(series_id, api_key, start, end)
        status = "ok" if not data.empty else "missing"
        frames[key] = data
        status_rows.append(
            {
                "source": "BLS",
                "series_key": key,
                "series_id": series_id,
                "status": status,
                "message": "" if status == "ok" else "No data returned",
            }
        )
    return frames, status_rows
