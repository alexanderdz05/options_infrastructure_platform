"""
FQEClient — programmatic access to the FQE Options Data Platform.

Supports historical queries, latest-snapshot lookup, and live streaming via polling. Both historical and live records live in the same table and are served by the same endpoint; the distinction is purely which timestamp range you query.
"""

from __future__ import annotations

import time as _time
from typing import TYPE_CHECKING, Callable

import requests

from .exceptions import FQEError

if TYPE_CHECKING:
    import pandas as pd

_API_PATH = "/api/v1/options"
_PAGE_SIZE = 500


class FQEClient:
    """
    Client for the FQE Options Data Platform.

    Args:
        base_url: Root URL of the FastAPI backend.
                  Defaults to http://localhost:8000 for local development.
                  Set to your hosted Render URL in production.

    Examples:
        >>> client = FQEClient()                             # local
        >>> client = FQEClient("https://fqe-options.onrender.com")  # hosted
    """

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get(self, params: dict) -> dict:
        url = f"{self.base_url}{_API_PATH}"
        clean = {k: v for k, v in params.items() if v is not None}
        resp = self._session.get(url, params=clean, timeout=30)
        if not resp.ok:
            raise FQEError(resp.status_code, resp.text)
        return resp.json()

    def _fetch_all(self, base_params: dict) -> list[dict]:
        """Auto-paginate until all matching records are retrieved."""
        data: list[dict] = []
        offset = 0
        while True:
            page = self._get({**base_params, "limit": _PAGE_SIZE, "offset": offset})
            data.extend(page["data"])
            offset += len(page["data"])
            if offset >= page["total"] or not page["data"]:
                break
        return data

    @staticmethod
    def _to_df(data: list[dict]) -> "pd.DataFrame":
        try:
            import pandas as pd
            return pd.DataFrame(data)
        except ImportError as exc:
            raise ImportError(
                "Install pandas to use as_dataframe=True:  pip install pandas"
            ) from exc

    # Public API
    # Queries historical data with filters, auto paginates so that you always get all matching records regardless of size.
    def get_options(
        self,
        ticker: str | None = None,
        *,
        option_type: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_strike: float | None = None,
        max_strike: float | None = None,
        expiration: str | None = None,
        limit: int | None = None,
        as_dataframe: bool = False,
    ) -> list[dict] | "pd.DataFrame":
        """
        Query options data (historical and live).

        When *limit* is None (the default), all matching records are fetched via automatic pagination.  Pass an integer to cap the result.

        Args:
            ticker:       Underlying symbol, e.g. "SPY" or "NVDA".
            option_type:  "call" or "put" (case-insensitive).
            start_date:   Earliest quote date, "YYYY-MM-DD".
            end_date:     Latest quote date, "YYYY-MM-DD".
            min_strike:   Minimum strike price.
            max_strike:   Maximum strike price.
            expiration:   Exact expiration date, "YYYY-MM-DD".
            limit:        Max records to return. None → return everything.
            as_dataframe: Return a pandas DataFrame instead of a list of dicts.

        Returns:
            list[dict] or pd.DataFrame with 15 fields per record:
            option_symbol, underlying, timestamp, expiration, option_type,
            strike, underlying_price, bid, ask, mid_price, implied_volatility,
            delta, volume, open_interest, theoretical_price.

        Examples:
            >>> client.get_options("SPY", start_date="2026-08-01", option_type="call")
            >>> client.get_options("NVDA", min_strike=150, max_strike=200, as_dataframe=True)
        """
        base_params = {
            "underlying":   ticker,
            "option_type":  option_type.lower() if option_type else None,
            "start_date":   start_date,
            "end_date":     end_date,
            "min_strike":   min_strike,
            "max_strike":   max_strike,
            "expiration":   expiration,
        }

        if limit is not None:
            data = self._get({**base_params, "limit": limit, "offset": 0})["data"]
        else:
            data = self._fetch_all(base_params)

        return self._to_df(data) if as_dataframe else data

    # Convenience wrapper that returns the most recent N records for a ticker
    def get_latest(
        self,
        ticker: str | None = None,
        *,
        option_type: str | None = None,
        limit: int = 500,
        as_dataframe: bool = False,
    ) -> list[dict] | "pd.DataFrame":
        """
        Return the most recent snapshot records for a ticker.

        The API always returns results sorted newest-first, so this gives you the latest live data that poll_live.py has written.

        Args:
            ticker:       Underlying symbol, e.g. "SPY".
            option_type:  "call" or "put" (case-insensitive).
            limit:        Number of records to return (default 500).
            as_dataframe: Return a pandas DataFrame.

        Examples:
            >>> client.get_latest("SPY")
            >>> client.get_latest("TSLA", option_type="put", limit=100, as_dataframe=True)
        """
        data = self._get({
            "underlying":  ticker,
            "option_type": option_type.lower() if option_type else None,
            "limit":       limit,
            "offset":      0,
        })["data"]
        return self._to_df(data) if as_dataframe else data

    # a blocking loop that polls every 60 seconds and calls the callback only with geniunely new records since the last poll
    def stream(
        self,
        tickers: list[str] | str,
        on_quote: Callable[[list[dict]], None],
        interval: int = 60,
    ) -> None:
        """
        Poll for new quotes on a fixed interval and deliver them to a callback.

        On the first tick, records the latest timestamp seen for each ticker as a watermark. Every subsequent tick delivers only records that arrived after that watermark, then advances it.  This means your callback only ever sees new data — no duplicates.

        Blocks indefinitely.  Stop with Ctrl+C.

        Args:
            tickers:   One ticker string or a list of tickers.
            on_quote:  Callable that receives a list[dict] of new records.
            interval:  Polling interval in seconds (default 60).

        Examples:
            >>> def handle(quotes):
            ...     for q in quotes:
            ...         print(q["underlying"], q["timestamp"], q["bid"], q["ask"])
            >>> client.stream(["SPY", "QQQ"], on_quote=handle, interval=60)
        """
        if isinstance(tickers, str):
            tickers = [tickers]

        # watermarks[ticker] = ISO timestamp string of the most recent record seen
        watermarks: dict[str, str] = {}

        print(f"Streaming {', '.join(tickers)} every {interval}s. Ctrl+C to stop.")

        while True:
            new_records: list[dict] = []

            for ticker in tickers:
                params: dict = {
                    "underlying": ticker,
                    "limit": _PAGE_SIZE,
                    "offset": 0,
                }
                # start_date filters at day granularity — we do precise filtering below
                if ticker in watermarks:
                    params["start_date"] = watermarks[ticker][:10]

                try:
                    quotes = self._get(params)["data"]

                    # Keep only records strictly newer than the watermark
                    if ticker in watermarks:
                        wm = watermarks[ticker]
                        quotes = [q for q in quotes if q["timestamp"] > wm]

                    if quotes:
                        watermarks[ticker] = max(q["timestamp"] for q in quotes)
                        new_records.extend(quotes)

                except FQEError:
                    pass  # don't crash the stream on a transient error

            if new_records:
                on_quote(new_records)

            _time.sleep(interval)