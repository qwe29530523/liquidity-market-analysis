from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
TW_MARGIN_MAIN = ROOT_DIR / "modules" / "tw_margin_growth_chart" / "main.py"


def main() -> int:
    command = [sys.executable, str(TW_MARGIN_MAIN)]
    return subprocess.call(command, cwd=ROOT_DIR)


if __name__ == "__main__":
    raise SystemExit(main())
