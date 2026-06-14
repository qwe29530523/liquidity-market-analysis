from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from calculate import (
    calculate_growth_metrics,
    calculate_weekly_growth_metrics,
    make_weekly_dataframe,
)
from fetch_data import fetch_market_data
from plot import plot_growth_chart, plot_margin_roc_window_compare


MODULE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = MODULE_DIR / "output"
WEEKLY_CSV_PATH = OUTPUT_DIR / "tw_margin_growth_weekly_data.csv"
DAILY_DEBUG_CSV_PATH = OUTPUT_DIR / "tw_margin_growth_data.csv"
CHART_PATH = OUTPUT_DIR / "tw_margin_growth_chart.png"
COMPARE_CSV_PATH = OUTPUT_DIR / "margin_roc_window_compare.csv"
COMPARE_CHART_PATH = OUTPUT_DIR / "margin_roc_window_compare.png"
WEEKLY_OUTPUT_COLUMNS = [
    "date",
    "weekly_taiex_close",
    "weekly_margin_balance",
    "index_yoy",
    "index_qoq",
    "margin_roc",
    "margin_roc_13w",
    "margin_roc_26w",
    "margin_roc_52w",
]
DAILY_OUTPUT_COLUMNS = [
    "date",
    "taiex_close",
    "margin_balance",
    "index_yoy",
    "index_qoq",
    "margin_roc",
]
COMPARE_OUTPUT_COLUMNS = [
    "date",
    "weekly_taiex_close",
    "weekly_margin_balance",
    "index_yoy",
    "index_qoq",
    "margin_roc_13w",
    "margin_roc_26w",
    "margin_roc_52w",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build TAIEX and margin growth chart.")
    parser.add_argument("--start", default="2012-01-01", help="Start date in YYYY-MM-DD format.")
    parser.add_argument(
        "--freq",
        choices=["weekly", "daily"],
        default="weekly",
        help="Official chart frequency. weekly is the formal model; daily is debug only.",
    )
    parser.add_argument("--ymin", type=float, default=-80, help="Chart y-axis minimum.")
    parser.add_argument("--ymax", type=float, default=180, help="Chart y-axis maximum.")
    parser.add_argument(
        "--margin-window-weeks",
        type=int,
        choices=[13, 26, 52],
        default=52,
        help="Formal margin ROC window for the gray line. Default is 52.",
    )
    parser.add_argument(
        "--smooth-weeks",
        type=int,
        default=1,
        help="Rolling mean weeks for the three weekly growth lines. Use 1 for no smoothing.",
    )
    return parser.parse_args()


def write_output_csv(data: pd.DataFrame, output_path: Path, columns: list[str]) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output = data.loc[:, columns].copy()
    output["date"] = pd.to_datetime(output["date"]).dt.strftime("%Y-%m-%d")
    output.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def main() -> None:
    args = parse_args()
    if args.smooth_weeks < 1:
        raise ValueError("--smooth-weeks must be 1 or greater")

    raw_data = fetch_market_data(start=args.start)
    if args.freq == "weekly":
        weekly = make_weekly_dataframe(raw_data)
        calculated = calculate_weekly_growth_metrics(
            weekly,
            margin_window_weeks=args.margin_window_weeks,
        )
        csv_path = write_output_csv(calculated, WEEKLY_CSV_PATH, WEEKLY_OUTPUT_COLUMNS)
        compare_csv_path = write_output_csv(
            calculated,
            COMPARE_CSV_PATH,
            COMPARE_OUTPUT_COLUMNS,
        )
        compare_chart_path = plot_margin_roc_window_compare(
            calculated,
            output_path=COMPARE_CHART_PATH,
            ymin=args.ymin,
            ymax=args.ymax,
        )
        chart_smooth_weeks = args.smooth_weeks
    else:
        calculated = calculate_growth_metrics(raw_data)
        csv_path = write_output_csv(calculated, DAILY_DEBUG_CSV_PATH, DAILY_OUTPUT_COLUMNS)
        compare_csv_path = None
        compare_chart_path = None
        chart_smooth_weeks = args.smooth_weeks

    chart_path = plot_growth_chart(
        calculated,
        output_path=CHART_PATH,
        ymin=args.ymin,
        ymax=args.ymax,
        smooth_weeks=chart_smooth_weeks,
    )

    latest = calculated.dropna(subset=["index_yoy", "index_qoq", "margin_roc"]).tail(1)
    latest_text = "No complete growth row available"
    if not latest.empty:
        row = latest.iloc[0]
        latest_text = (
            f"{row['date']:%Y-%m-%d}: "
            f"index_yoy={row['index_yoy']:.2f}, "
            f"index_qoq={row['index_qoq']:.2f}, "
            f"margin_roc={row['margin_roc']:.2f}"
        )

    print(f"CSV: {csv_path}")
    print(f"Chart: {chart_path}")
    if compare_csv_path is not None and compare_chart_path is not None:
        print(f"Compare CSV: {compare_csv_path}")
        print(f"Compare chart: {compare_chart_path}")
    print(f"Frequency: {args.freq}")
    if args.freq == "weekly":
        print(f"Margin window weeks: {args.margin_window_weeks}")
    print(f"Rows: {len(calculated)}")
    print(
        "Date range: "
        f"{calculated['date'].min():%Y-%m-%d} to {calculated['date'].max():%Y-%m-%d}"
    )
    print(f"Latest complete metrics: {latest_text}")


if __name__ == "__main__":
    main()
