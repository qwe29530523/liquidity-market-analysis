from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import pandas as pd
import requests


YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII"
FINMIND_DATA_URL = "https://api.finmindtrade.com/api/v4/data"
DEFAULT_HEADERS = {"User-Agent": "Mozilla/5.0"}


def _parse_date(value: str | date | None, default: date | None = None) -> date:
    if value is None:
        if default is None:
            raise ValueError("Date value is required")
        return default
    if isinstance(value, date):
        return value
    return datetime.strptime(value, "%Y-%m-%d").date()


def _to_unix_timestamp(value: date) -> int:
    moment = datetime.combine(value, datetime.min.time(), tzinfo=timezone.utc)
    return int(moment.timestamp())


def fetch_taiex_close(start: str | date, end: str | date | None = None) -> pd.DataFrame:
    start_date = _parse_date(start)
    end_date = _parse_date(end, default=date.today())
    params = {
        "period1": _to_unix_timestamp(start_date),
        "period2": _to_unix_timestamp(end_date + timedelta(days=1)),
        "interval": "1d",
        "events": "history",
    }

    response = requests.get(YAHOO_CHART_URL, params=params, headers=DEFAULT_HEADERS, timeout=60)
    response.raise_for_status()
    payload: dict[str, Any] = response.json()
    chart = payload.get("chart", {})
    if chart.get("error"):
        raise RuntimeError(f"Yahoo Finance error: {chart['error']}")

    results = chart.get("result") or []
    if not results:
        raise RuntimeError("Yahoo Finance returned no TAIEX data")

    result = results[0]
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []

    data = pd.DataFrame({"timestamp": timestamps, "taiex_close": closes})
    if data.empty:
        raise RuntimeError("Yahoo Finance returned an empty TAIEX close series")

    data["date"] = (
        pd.to_datetime(data["timestamp"], unit="s", utc=True)
        .dt.tz_convert("Asia/Taipei")
        .dt.date
    )
    data = data.dropna(subset=["taiex_close"])
    data = data[["date", "taiex_close"]].drop_duplicates(subset=["date"], keep="last")
    data["date"] = pd.to_datetime(data["date"])
    return data.sort_values("date").reset_index(drop=True)


def fetch_margin_balance(start: str | date, end: str | date | None = None) -> pd.DataFrame:
    start_date = _parse_date(start)
    end_date = _parse_date(end, default=date.today())
    params = {
        "dataset": "TaiwanStockTotalMarginPurchaseShortSale",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
    }

    response = requests.get(FINMIND_DATA_URL, params=params, headers=DEFAULT_HEADERS, timeout=60)
    response.raise_for_status()
    payload: dict[str, Any] = response.json()
    if payload.get("status") not in (None, 200):
        raise RuntimeError(f"FinMind error: {payload.get('msg', payload)}")

    rows = payload.get("data") or []
    data = pd.DataFrame(rows)
    if data.empty:
        raise RuntimeError("FinMind returned an empty margin balance series")

    data = data[data["name"] == "MarginPurchaseMoney"].copy()
    if data.empty:
        raise RuntimeError("FinMind returned no MarginPurchaseMoney rows")

    data["date"] = pd.to_datetime(data["date"])
    data["margin_balance"] = pd.to_numeric(data["TodayBalance"], errors="coerce")
    data = data.dropna(subset=["margin_balance"])
    data = data[["date", "margin_balance"]].drop_duplicates(subset=["date"], keep="last")
    return data.sort_values("date").reset_index(drop=True)


def fetch_market_data(start: str | date, end: str | date | None = None) -> pd.DataFrame:
    taiex = fetch_taiex_close(start=start, end=end)
    margin = fetch_margin_balance(start=start, end=end)
    merged = pd.merge(taiex, margin, on="date", how="inner")
    if merged.empty:
        raise RuntimeError("No overlapping dates between TAIEX and margin balance data")
    return merged.sort_values("date").reset_index(drop=True)
