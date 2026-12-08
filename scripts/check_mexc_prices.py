from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Ensure src/ on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mexc.client import get_futures_price  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Fetch MEXC futures prices for one or more symbols (e.g., BTC_USDT)")
    p.add_argument("--symbols", nargs="+", required=True, help="One or more MEXC futures symbols like BTC_USDT ETH_USDT")
    p.add_argument("--timeout", type=float, default=5.0, help="HTTP timeout seconds (default 5.0)")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    for symbol in args.symbols:
        price = get_futures_price(symbol, timeout=args.timeout)
        print(f"{price.symbol}: last={price.last} bid={price.bid} ask={price.ask} time={price.time.isoformat()}")


if __name__ == "__main__":
    main()


