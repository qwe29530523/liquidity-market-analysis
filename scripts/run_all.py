from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
MODULES = [
    ROOT_DIR / "modules" / "tw_margin_growth_chart" / "main.py",
    ROOT_DIR / "modules" / "oil_rate_inflation_pressure" / "main.py",
]


def main() -> int:
    exit_code = 0
    for module_main in MODULES:
        print(f"Running {module_main.relative_to(ROOT_DIR)}")
        result = subprocess.call([sys.executable, str(module_main)], cwd=ROOT_DIR)
        if result != 0:
            print(f"WARNING: {module_main.relative_to(ROOT_DIR)} exited with code {result}.")
            exit_code = result
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
