from __future__ import annotations

from io import StringIO
from typing import Any

import pandas as pd
import requests


FRED_API_URL = "https://api.stlouisfed.org/fred/series/observations"
FRED_PUBLIC_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def parse_fred_observations(payload: dict[str, Any]) -> pd.DataFrame:
    rows = payload.get("observations") or []
    data = pd.DataFrame(rows)
    if data.empty:
        return pd.DataFrame(columns=["date", "value"])

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["value"] = pd.to_numeric(data["value"].replace(".", pd.NA), errors="coerce")
    data = data.dropna(subset=["date"])
    return data[["date", "value"]].sort_values("date").reset_index(drop=True)


def parse_fred_public_csv(text: str, series_id: str) -> pd.DataFrame:
    data = pd.read_csv(StringIO(text))
    if data.empty:
        return pd.DataFrame(columns=["date", "value"])

    date_column = "DATE" if "DATE" in data.columns else data.columns[0]
    value_column = series_id if series_id in data.columns else data.columns[-1]
    data = data.rename(columns={date_column: "date", value_column: "value"})
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["value"] = pd.to_numeric(data["value"].replace(".", pd.NA), errors="coerce")
    data = data.dropna(subset=["date"])
    return data[["date", "value"]].sort_values("date").reset_index(drop=True)


def fetch_fred_series(series_id: str, api_key: str | None, start: str) -> pd.DataFrame:
    try:
        if api_key:
            response = requests.get(
                FRED_API_URL,
                params={
                    "series_id": series_id,
                    "api_key": api_key,
                    "file_type": "json",
                    "observation_start": start,
                },
                timeout=60,
            )
            response.raise_for_status()
            data = parse_fred_observations(response.json())
        else:
            print(f"WARNING: FRED_API_KEY missing; using public CSV fallback for {series_id}.")
            response = requests.get(
                FRED_PUBLIC_CSV_URL,
                params={"id": series_id},
                timeout=60,
            )
            response.raise_for_status()
            data = parse_fred_public_csv(response.text, series_id)

        start_date = pd.to_datetime(start)
        data = data[data["date"] >= start_date]
        if data.empty:
            print(f"WARNING: FRED series {series_id} returned no data after {start}.")
        return data.reset_index(drop=True)
    except Exception as exc:
        print(f"WARNING: FRED series {series_id} skipped: {exc}")
        return pd.DataFrame(columns=["date", "value"])
