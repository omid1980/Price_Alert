from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Ensure src/ on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from notify.tg import send_telegram_message, TelegramError  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Send a test Telegram message using config.yaml credentials")
    p.add_argument("--text", default="Test message from Price_Alert", help="Message text (default: 'Test message from Price_Alert')")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        send_telegram_message(args.text)
        print("Telegram message sent.")
    except TelegramError as e:
        print(f"Failed to send telegram message: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()


