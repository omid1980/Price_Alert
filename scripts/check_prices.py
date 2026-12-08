from __future__ import annotations

import argparse
from typing import List
from pathlib import Path
import sys

# Ensure the repository's src/ is on sys.path when running the script directly
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mt5.client import get_mt5_price
import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch current MT5 prices for one or more symbols",
    )
    parser.add_argument(
        "--account",
        type=int,
        required=False,
        help="MT5 account number (overrides config.yaml if provided)",
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        required=True,
        help="One or more MT5 symbols (e.g., BTCUSDm ETHUSDm)",
    )
    parser.add_argument(
        "--terminal-path",
        dest="terminal_path",
        default=None,
        help="Optional path to terminal64.exe (overrides config.yaml if provided)",
    )
    parser.add_argument(
        "--password",
        default=None,
        help="Optional MT5 account password (if terminal isn't pre-logged)",
    )
    parser.add_argument(
        "--server",
        default=None,
        help="Optional MT5 server name (e.g., 'Broker-Real')",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Initialize/login timeout seconds (default: 10)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Try to read account/terminal/server from YAML without requiring .env
    config_path = PROJECT_ROOT / "src" / "config.yaml"

    account_number = args.account
    terminal_path = args.terminal_path
    server = args.server
    password = args.password

    if config_path.exists():
        try:
            with config_path.open("r", encoding="utf-8") as f:
                raw = yaml.safe_load(f) or {}
            mt5_cfg = raw.get("mt5") or {}
            if account_number is None:
                account_number = mt5_cfg.get("account_number")
            if terminal_path is None:
                terminal_path = mt5_cfg.get("terminal_path")
            if server is None:
                server = mt5_cfg.get("server")
        except Exception:
            pass

    if account_number is None:
        raise SystemExit("MT5 account number is required (provide --account or set app.mt5.account_number in src/config.yaml)")

    for symbol in args.symbols:
        price = get_mt5_price(
            account_number=account_number,
            mt5_symbol=symbol,
            terminal_path=terminal_path,
            timeout=args.timeout,
            password=password,
            server=server,
        )
        print(
            f"{price.symbol}: bid={price.bid} ask={price.ask} last={price.last} time={price.time.isoformat()}"
        )


if __name__ == "__main__":
    main()


