from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, List, Optional
import time

from config.settings import get_settings
from mexc.client import get_futures_price, MexcError
from mt5.client import Mt5Client, Mt5Error
from notify.tg import send_telegram_message


@dataclass
class ComparisonResult:
    symbol: str
    mexc_symbol: str
    mt5_symbol: str
    mexc_bid: Optional[float]
    mexc_ask: Optional[float]
    mt5_bid: float
    mt5_ask: float
    diff1_mexcBid_minus_mt5Ask: Optional[float]
    diff2_mt5Bid_minus_mexcAsk: Optional[float]
    time: datetime


def _compute_diffs(
    mexc_bid: Optional[float],
    mexc_ask: Optional[float],
    mt5_bid: float,
    mt5_ask: float,
) -> tuple[Optional[float], Optional[float]]:
    # New definitions:
    # diff1 = MEXC bid - MT5 ask
    # diff2 = MT5 bid - MEXC ask
    diff1 = None if mexc_bid is None else float(mexc_bid) - float(mt5_ask)
    diff2 = None if mexc_ask is None else float(mt5_bid) - float(mexc_ask)
    return diff1, diff2


def _to_pips(value: Optional[float]) -> Optional[int]:
    if value is None:
        return None
    return int(round(value * 10000))


def compare_once(mt5_client: Mt5Client) -> List[ComparisonResult]:
    settings = get_settings("src/config.yaml")
    results: List[ComparisonResult] = []

    for cfg in settings.app.symbols:
        mexc_price = None
        mt5_price = None
        mexc_error: Optional[str] = None
        mt5_error: Optional[str] = None

        try:
            mexc_price = get_futures_price(cfg.mexc_symbol)
        except MexcError as e:
            mexc_error = str(e)

        try:
            mt5_price = mt5_client.get_price(cfg.mt5_symbol)
        except Mt5Error as e:
            mt5_error = str(e)

        if mt5_price is None:
            # Cannot compute without MT5 side; report placeholder
            now = datetime.now(timezone.utc)
            results.append(
                ComparisonResult(
                    symbol=cfg.symbol,
                    mexc_symbol=cfg.mexc_symbol,
                    mt5_symbol=cfg.mt5_symbol,
                    mexc_bid=None,
                    mexc_ask=None,
                    mt5_bid=0.0,
                    mt5_ask=0.0,
                    diff1_mexcBid_minus_mt5Ask=None,
                    diff2_mt5Bid_minus_mexcAsk=None,
                    time=now,
                )
            )
            continue

        mexc_bid = mexc_price.bid if mexc_price else None
        mexc_ask = mexc_price.ask if mexc_price else None
        diff1, diff2 = _compute_diffs(mexc_bid, mexc_ask, mt5_price.bid, mt5_price.ask)

        result = (
            ComparisonResult(
                symbol=cfg.symbol,
                mexc_symbol=cfg.mexc_symbol,
                mt5_symbol=cfg.mt5_symbol,
                mexc_bid=mexc_bid,
                mexc_ask=mexc_ask,
                mt5_bid=mt5_price.bid,
                mt5_ask=mt5_price.ask,
                diff1_mexcBid_minus_mt5Ask=diff1,
                diff2_mt5Bid_minus_mexcAsk=diff2,
                time=(
                    (lambda _ts: min(_ts) if _ts else datetime.now(timezone.utc))(
                        [
                            t
                            for t in [
                                mexc_price.time if mexc_price else None,
                                mt5_price.time,
                            ]
                            if t is not None
                        ]
                    )
                ),
            )
        )
        results.append(result)

        # Alerting threshold: interpret values < 1.0 as price units (scale to pips),
        # otherwise treat as already in pips (integer-friendly config like 20 means 20 pips)
        _thr = cfg.threshold_abs
        threshold = int(round(_thr * 10000)) if _thr < 1 else int(round(_thr))
        d1_pips = _to_pips(result.diff1_mexcBid_minus_mt5Ask)
        d2_pips = _to_pips(result.diff2_mt5Bid_minus_mexcAsk)
        iso_time = result.time.isoformat()
        # Trigger only when diffs are positive and reach/exceed threshold
        if d1_pips is not None and d1_pips >= threshold:
            send_telegram_message(
                text=(
                    f"{iso_time}\n"
                    f"{result.mt5_symbol} Diff 1 > {threshold}"
                )
            )
        if d2_pips is not None and d2_pips >= threshold:
            send_telegram_message(
                text=(
                    f"{iso_time}\n"
                    f"{result.mt5_symbol} Diff 2 > {threshold}"
                )
            )

    return results


def run_monitor(interval_seconds: int = 5) -> None:
    settings = get_settings("src/config.yaml")
    if not settings.app.mt5 or not settings.app.mt5.account_number:
        raise RuntimeError("Missing mt5.account_number in src/config.yaml")

    mt5_client = Mt5Client(
        account_number=settings.app.mt5.account_number,
        terminal_path=settings.app.mt5.terminal_path,
    )

    try:
        mt5_client.connect()
        while True:
            rows = compare_once(mt5_client)
            ts = datetime.now(timezone.utc).isoformat()
            print(f"[{ts}] Prices:")
            for r in rows:
                d1_pips = _to_pips(r.diff1_mexcBid_minus_mt5Ask)
                d2_pips = _to_pips(r.diff2_mt5Bid_minus_mexcAsk)
                print(
                    f"- {r.symbol} (M:{r.mexc_symbol} / T:{r.mt5_symbol}) "
                    f"MEXC bid/ask={r.mexc_bid}/{r.mexc_ask} | MT5 bid/ask={r.mt5_bid}/{r.mt5_ask} "
                    f"| diff1={d1_pips} diff2={d2_pips}"
                )
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        pass
    finally:
        mt5_client.shutdown()


