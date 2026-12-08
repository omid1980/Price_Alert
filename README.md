# Price_Alert

A small Python tool I wrote while learning how to pull market data from two very different places and compare them.

It fetches the price of the same instrument (for example EUR/USD) from **MetaTrader 5** and from **MEXC futures**, calculates the difference between them, and sends a message to **Telegram** when the gap goes above a threshold you set.

I mostly built it to practise:

- talking to MetaTrader 5 from Python with the official `MetaTrader5` package,
- calling a public REST API (MEXC futures ticker, no API key needed),
- validating config with `pydantic` and loading it from YAML,
- sending notifications with the Telegram Bot API,
- keeping a small project tidy (`src/` layout, separate clients, a test or two).

> **Educational project only.** This is not trading software, it doesn't place any orders, and nothing here is financial advice. Prices from different brokers and exchanges differ for many reasons (spreads, fees, latency), so a "gap" on screen rarely means anything you could actually use. Please play with it on a demo account.

## How it works

```
MT5 (bid/ask) ─┐
               ├─► compare.monitor ─► diff > threshold? ─► Telegram message
MEXC (bid/ask) ┘
```

For each symbol it calculates two differences:

- `MEXC bid − MT5 ask`
- `MT5 bid − MEXC ask`

and converts them to pips for the alert message.

## Project layout

```
src/
  config.yaml          # symbols, thresholds, MT5 + Telegram settings
  config/settings.py   # pydantic models for the config
  mexc/client.py       # MEXC futures ticker
  mt5/client.py        # thin MetaTrader 5 wrapper
  compare/monitor.py   # comparison loop
  notify/tg.py         # Telegram sender
scripts/
  run_monitor.py       # main entry point
  check_prices.py, check_mexc_prices.py, test_telegram.py
tests/
```

## Setup

Requires Windows (the `MetaTrader5` package only works there) and an MT5 terminal that is installed and logged in.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Edit `src/config.yaml`:

```yaml
symbols:
  - symbol: EURUSD
    mexc_symbol: EUR_USDT
    mt5_symbol: EURUSD
    threshold_abs: 30.0

mt5:
  account_number: 12345678

telegram:
  bot_token: "YOUR_TELEGRAM_BOT_TOKEN"
  chat_id: "YOUR_TELEGRAM_CHAT_ID"
```

Don't commit your real token. Using environment variables or a local `.env` file (already in `.gitignore`) is the safer option.

## Run

```bash
python scripts/run_monitor.py --interval 5
```

Quick checks:

```bash
python scripts/check_prices.py        # MT5 prices
python scripts/check_mexc_prices.py   # MEXC prices
python scripts/test_telegram.py       # send a test message
```

## Status

A finished-enough learning exercise. It does one small thing and was a nice way to get comfortable with these APIs.
