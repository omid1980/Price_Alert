from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

try:
    import MetaTrader5 as mt5  # type: ignore
except Exception as _import_error:  # pragma: no cover
    mt5 = None  # type: ignore
    _MT5_IMPORT_ERROR = _import_error


class Mt5Error(RuntimeError):
    """Raised for MT5 interaction errors."""


@dataclass
class Price:
    """Simple price snapshot for an MT5 symbol."""
    symbol: str
    bid: float
    ask: float
    last: float
    time: datetime


class Mt5Client:
    """Thin client for connecting to MetaTrader 5 and fetching quotes."""

    def __init__(
        self,
        account_number: int,
        terminal_path: Optional[str] = None,
        timeout: int = 10,
        password: Optional[str] = None,
        server: Optional[str] = None,
    ) -> None:
        self.account_number = int(account_number)
        self.terminal_path = terminal_path
        self.timeout = timeout
        self.password = password
        self.server = server
        self._initialized = False

    def connect(self) -> None:
        """Initialize the MT5 connection and ensure we are logged into the requested account.

        If the terminal already has the account logged in and stored, this works without a password.
        Optionally accepts explicit `password` and `server` for reliable logins.
        """
        if mt5 is None:  # pragma: no cover
            details = f" (import error: {_MT5_IMPORT_ERROR})" if '_MT5_IMPORT_ERROR' in globals() else ""
            raise Mt5Error(
                "MetaTrader5 package is not available in this environment. "
                "Install and run with Windows Python or execute via python.exe from WSL." + details
            )
        init_kwargs = {"timeout": self.timeout}
        if self.terminal_path:
            init_kwargs["path"] = self.terminal_path
        if not mt5.initialize(**init_kwargs):
            err = mt5.last_error()
            extra = f" | terminal_path={self.terminal_path}" if self.terminal_path else ""
            raise Mt5Error(f"MT5 initialize failed: {err}{extra}")
        self._initialized = True

        # If already connected to the desired account, nothing to do.
        info = mt5.account_info()
        if info and info.login == self.account_number:
            return

        # Try explicit login when credentials/server provided; otherwise attempt login by account only.
        if self.password or self.server:
            ok = mt5.login(login=self.account_number, password=self.password, server=self.server)
        else:
            ok = mt5.login(self.account_number)

        if not ok:
            raise Mt5Error(f"MT5 login failed for account {self.account_number}: {mt5.last_error()}")

    def is_connected(self) -> bool:
        info = mt5.account_info()
        return bool(info and info.login == self.account_number)

    def shutdown(self) -> None:
        if self._initialized:
            mt5.shutdown()
            self._initialized = False

    def _ensure_symbol(self, symbol: str) -> None:
        if mt5 is None:  # pragma: no cover
            details = f" (import error: {_MT5_IMPORT_ERROR})" if '_MT5_IMPORT_ERROR' in globals() else ""
            raise Mt5Error(
                "MetaTrader5 package is not available in this environment. "
                "Install and run with Windows Python or execute via python.exe from WSL." + details
            )
        info = mt5.symbol_info(symbol)
        if info is None:
            raise Mt5Error(f"Symbol not found: {symbol}")
        if not info.visible:
            if not mt5.symbol_select(symbol, True):
                raise Mt5Error(f"Failed to select symbol: {symbol}")

    def get_price(self, symbol: str) -> Price:
        """Return the current price snapshot for the given MT5 symbol."""
        if mt5 is None:  # pragma: no cover
            details = f" (import error: {_MT5_IMPORT_ERROR})" if '_MT5_IMPORT_ERROR' in globals() else ""
            raise Mt5Error(
                "MetaTrader5 package is not available in this environment. "
                "Install and run with Windows Python or execute via python.exe from WSL." + details
            )
        self._ensure_symbol(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise Mt5Error(f"Failed to get tick for symbol: {symbol}")

        timestamp = getattr(tick, "time", None)
        if timestamp is None:
            dt = datetime.now(timezone.utc)
        else:
            dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)

        bid = float(getattr(tick, "bid", 0.0))
        ask = float(getattr(tick, "ask", 0.0))
        last = float(getattr(tick, "last", 0.0))

        return Price(symbol=symbol, bid=bid, ask=ask, last=last, time=dt)


def get_mt5_price(
    account_number: int,
    mt5_symbol: str,
    *,
    terminal_path: Optional[str] = None,
    timeout: int = 10,
    password: Optional[str] = None,
    server: Optional[str] = None,
) -> Price:
    """Convenience function to fetch a one-off price snapshot from MT5."""
    client = Mt5Client(
        account_number=account_number,
        terminal_path=terminal_path,
        timeout=timeout,
        password=password,
        server=server,
    )
    try:
        client.connect()
        return client.get_price(mt5_symbol)
    finally:
        client.shutdown()


