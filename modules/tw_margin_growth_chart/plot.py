from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from calculate import smooth_growth_columns


LINE_SPECS = (
    ("margin_roc", "Margin ROC / 融資變化率", "#9a9a9a", 1.8),
    ("index_qoq", "Index QoQ / 指數季增率", "#2f7ed8", 1.8),
    ("index_yoy", "Index YoY / 指數年增率", "#f28e2b", 2.0),
)

COMPARE_LINE_SPECS = (
    ("margin_roc_13w", "Margin ROC 13W", "#9a9a9a", 1.6),
    ("margin_roc_26w", "Margin ROC 26W", "#555555", 1.7),
    ("margin_roc_52w", "Margin ROC 52W", "#000000", 1.8),
    ("index_yoy", "Index YoY / 指數年增率", "#f28e2b", 2.0),
    ("index_qoq", "Index QoQ / 指數季增率", "#2f7ed8", 1.8),
)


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


def plot_growth_chart(
    data: pd.DataFrame,
    output_path: str | Path,
    ymin: float,
    ymax: float,
    smooth_weeks: int = 1,
) -> Path:
    if ymin >= ymax:
        raise ValueError("ymin must be smaller than ymax")

    _configure_font()
    plot_data = smooth_growth_columns(data, smooth_weeks=smooth_weeks)
    plot_data = plot_data.dropna(subset=["index_yoy", "index_qoq", "margin_roc"], how="all")
    if plot_data.empty:
        raise RuntimeError("Not enough data to plot growth metrics")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(16, 8), facecolor="white")
    ax.set_facecolor("white")

    bottom_bar = plot_data["margin_roc"].clip(-30, 30) / 30
    ax.bar(
        plot_data["date"],
        bottom_bar * 4,
        bottom=-4,
        width=5,
        color="#b8b8b8",
        alpha=0.25,
        linewidth=0,
        zorder=1,
    )

    for column, label, color, linewidth in LINE_SPECS:
        ax.plot(
            plot_data["date"],
            plot_data[column],
            label=label,
            color=color,
            linewidth=linewidth,
            alpha=0.95,
            zorder=3,
        )

    ax.axhline(0, color="#3A3A3A", linewidth=0.8, alpha=0.8, zorder=2)
    ax.set_ylim(ymin, ymax)
    ax.set_ylabel("")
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
    ax.tick_params(axis="y", labelleft=False)

    fig.tight_layout()
    fig.savefig(output, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


def plot_margin_roc_window_compare(
    data: pd.DataFrame,
    output_path: str | Path,
    ymin: float,
    ymax: float,
) -> Path:
    if ymin >= ymax:
        raise ValueError("ymin must be smaller than ymax")

    required_columns = {
        "date",
        "index_yoy",
        "index_qoq",
        "margin_roc_13w",
        "margin_roc_26w",
        "margin_roc_52w",
    }
    missing_columns = required_columns - set(data.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Missing required columns: {missing}")

    _configure_font()
    plot_data = data.copy()
    plot_data["date"] = pd.to_datetime(plot_data["date"])
    plot_data = plot_data.sort_values("date")
    plot_data = plot_data.dropna(
        subset=["index_yoy", "index_qoq", "margin_roc_13w", "margin_roc_26w", "margin_roc_52w"],
        how="all",
    )
    if plot_data.empty:
        raise RuntimeError("Not enough data to plot margin ROC window comparison")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(16, 8), facecolor="white")
    ax.set_facecolor("white")

    for column, label, color, linewidth in COMPARE_LINE_SPECS:
        ax.plot(
            plot_data["date"],
            plot_data[column],
            label=label,
            color=color,
            linewidth=linewidth,
            alpha=0.95,
        )

    ax.axhline(0, color="#3A3A3A", linewidth=0.8, alpha=0.8)
    ax.set_ylim(ymin, ymax)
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
