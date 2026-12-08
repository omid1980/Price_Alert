from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Ensure src/ on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from compare.monitor import run_monitor  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run MEXC<->MT5 price diff monitor")
    p.add_argument("--interval", type=int, default=5, help="Refresh interval in seconds (default 5)")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    run_monitor(interval_seconds=args.interval)


if __name__ == "__main__":
    main()


