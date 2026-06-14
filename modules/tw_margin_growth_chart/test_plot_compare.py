from pathlib import Path
import sys

import pandas as pd


MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))

from plot import plot_margin_roc_window_compare


def test_plot_margin_roc_window_compare_writes_png(tmp_path):
    weekly = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-05", periods=60, freq="W-FRI"),
            "index_yoy": [float(i % 20) for i in range(60)],
            "index_qoq": [float((i % 12) - 6) for i in range(60)],
            "margin_roc_13w": [float((i % 16) - 8) for i in range(60)],
            "margin_roc_26w": [float((i % 24) - 12) for i in range(60)],
            "margin_roc_52w": [float((i % 30) - 15) for i in range(60)],
        }
    )
    output_path = tmp_path / "margin_roc_window_compare.png"

    result = plot_margin_roc_window_compare(
        weekly,
        output_path=output_path,
        ymin=-80,
        ymax=180,
    )

    assert result == output_path
    assert output_path.exists()
    assert output_path.stat().st_size > 0
