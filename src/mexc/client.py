from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import requests


class MexcError(RuntimeError):
    """Raised for MEXC interaction errors."""


@dataclass
class MexcPrice:
    symbol: str
    last: float
    bid: Optional[float]
    ask: Optional[float]
    time: datetime


def _parse_timestamp_ms(value: Optional[int]) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    # value is milliseconds since epoch
    return datetime.fromtimestamp(value / 1000.0, tz=timezone.utc)


def get_futures_price(symbol: str, *, timeout: float = 5.0) -> MexcPrice:
    """Fetch current MEXC futures price snapshot for a single symbol (e.g., "BTC_USDT").

    Uses the public REST endpoint; no API key required.
    """
    url = "https://contract.mexc.com/api/v1/contract/ticker"
    params = {"symbol": symbol}
    try:
        resp = requests.get(url, params=params, timeout=timeout)
    except Exception as e:
        raise MexcError(f"request failed for {symbol}: {e}") from e

    if not resp.ok:
        raise MexcError(f"HTTP {resp.status_code} for {symbol}: {resp.text[:200]}")

    try:
        payload = resp.json()
    except Exception as e:
        raise MexcError(f"invalid JSON for {symbol}: {e}") from e

    # MEXC futures responses typically: { success: true, code: 0, data: { ... } }
    success = bool(payload.get("success", False))
    if not success:
        code = payload.get("code")
        msg = payload.get("message") or payload.get("msg")
        raise MexcError(f"API error for {symbol}: code={code} msg={msg}")

    data = payload.get("data") or {}
    # Some deployments return list when no symbol is provided; ensure dict
    if isinstance(data, list):
        # try to find the requested symbol entry
        matched = next((d for d in data if d.get("symbol") == symbol), None)
        if not matched:
            raise MexcError(f"symbol not present in response: {symbol}")
        data = matched

    last = float(data.get("lastPrice") or data.get("last_price") or data.get("last") or 0.0)
    bid = data.get("bid1") or data.get("bestBidPrice") or data.get("bid")
    ask = data.get("ask1") or data.get("bestAskPrice") or data.get("ask")
    bid_f = float(bid) if bid is not None else None
    ask_f = float(ask) if ask is not None else None

    ts = data.get("timestamp") or data.get("ts") or data.get("time")
    dt = _parse_timestamp_ms(ts if isinstance(ts, int) else None)

    return MexcPrice(symbol=symbol, last=float(last), bid=bid_f, ask=ask_f, time=dt)


