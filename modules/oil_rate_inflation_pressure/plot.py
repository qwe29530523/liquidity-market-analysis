from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd


def _configure_font() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft JhengHei",
        "Microsoft YaHei",
        "Noto Sans CJK TC",
        "Noto Sans CJK SC",
        "SimHei",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def plot_oil_rate_inflation_pressure(
    data: pd.DataFrame,
    output_path: str | Path,
    oil_ymin: float,
    oil_ymax: float,
    macro_ymin: float,
    macro_ymax: float,
) -> Path:
    _configure_font()
    if oil_ymin >= oil_ymax:
        raise ValueError("oil_ymin must be smaller than oil_ymax")
    if macro_ymin >= macro_ymax:
        raise ValueError("macro_ymin must be smaller than macro_ymax")

    plot_data = data.copy()
    plot_data["date"] = pd.to_datetime(plot_data["date"])
    plot_data = plot_data.sort_values("date")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax_left = plt.subplots(figsize=(16, 8), facecolor="white")
    ax_right = ax_left.twinx()
    ax_left.set_facecolor("white")

    left_line = ax_left.plot(
        plot_data["date"],
        plot_data["wti_52w_roc"],
        color="#8f8f8f",
        linewidth=2.0,
        label="WTI 52W ROC",
    )
    right_lines = []
    right_lines += ax_right.plot(
        plot_data["date"],
        plot_data["cpi_yoy"],
        color="#f28e2b",
        linewidth=2.0,
        label="CPI YoY",
    )
    right_lines += ax_right.plot(
        plot_data["date"],
        plot_data["breakeven_5y"],
        color="#2f7ed8",
        linewidth=1.9,
        label="5Y Breakeven Inflation",
    )
    right_lines += ax_right.plot(
        plot_data["date"],
        plot_data["nominal_10y"],
        color="#d62728",
        linewidth=1.9,
        label="10Y Yield",
    )

    ax_left.axhline(0, color="#3A3A3A", linewidth=0.8, alpha=0.8)
    ax_left.set_ylim(oil_ymin, oil_ymax)
    ax_right.set_ylim(macro_ymin, macro_ymax)
    ax_left.grid(axis="y", color="#E8E8E8", linewidth=0.7)
    ax_left.grid(axis="x", visible=False)

    ax_left.xaxis.set_major_locator(mdates.YearLocator(base=1))
    ax_left.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.autofmt_xdate(rotation=0, ha="center")

    lines = left_line + right_lines
    labels = [line.get_label() for line in lines]
    ax_left.legend(lines, labels, loc="lower left", frameon=False)

    for ax in (ax_left, ax_right):
        ax.tick_params(axis="both", colors="#4A4A4A")
        ax.spines["top"].set_visible(False)
    ax_left.spines["left"].set_color("#D0D0D0")
    ax_left.spines["bottom"].set_color("#D0D0D0")
    ax_right.spines["right"].set_color("#D0D0D0")

    fig.tight_layout()
    fig.savefig(output, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


def plot_wti_futures_curve(
    data: pd.DataFrame,
    output_path: str | Path,
) -> Path:
    _configure_font()
    plot_data = data.copy()
    plot_data["date"] = pd.to_datetime(plot_data["date"])
    plot_data = plot_data.sort_values("date")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(16, 8), facecolor="white")
    ax.set_facecolor("white")
    ax.plot(plot_data["date"], plot_data["wti_m1_m2"], label="WTI M1-M2", color="#4f4f4f", linewidth=1.9)
    ax.plot(plot_data["date"], plot_data["wti_m2_m3"], label="WTI M2-M3", color="#2f7ed8", linewidth=1.9)
    ax.plot(plot_data["date"], plot_data["wti_m1_m4"], label="WTI M1-M4", color="#f28e2b", linewidth=2.0)

    ax.axhline(0, color="#3A3A3A", linewidth=0.8, alpha=0.8)
    ax.grid(axis="y", color="#E8E8E8", linewidth=0.7)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", frameon=False)

    ax.xaxis.set_major_locator(mdates.YearLocator(base=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.autofmt_xdate(rotation=0, ha="center")

    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#D0D0D0")
    ax.spines["bottom"].set_color("#D0D0D0")
    ax.tick_params(axis="both", colors="#4A4A4A")

    fig.tight_layout()
    fig.savefig(output, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output
