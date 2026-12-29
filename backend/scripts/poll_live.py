"""
FQE Live Market Simulator.

Generates synthetic options snapshots every POLL_INTERVAL_MINUTES (currently 15 minutes) during simulated market hours (9:30 AM - 4:00 PM ET, Mon-Fri) and inserts them into option_quotes.

Prices evolve via intraday GBM from the same deterministic baseline as seed_historical.py,
ensuring continuity with the stored historical dataset.

Keeps the database growing in real time
"""

import math
import random
import sys
import time as _time
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models.option_quote import OptionQuote
from app.providers.normalize import normalize_quotes, validate_quotes
from app.providers.synthetic_provider import get_synthetic_chain
from app.providers.synthetic_ticker_data import TICKER_CONFIG


# Configuration
POLL_INTERVAL_MINUTES = 15
FORWARD_MONTHS = 4
EASTERN = ZoneInfo("America/New_York")

# Must match seed_historical.py START_DATE so GBM prices are continuous
HISTORICAL_START = date(2026, 8, 1)

MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)
TRADING_MINUTES = 390  # 9:30 AM to 4:00 PM


# Price simulation (consistent with seed_historical.py)
def _simulate_base_price(ticker: str, as_of: date) -> float:
    """
    GBM walk from HISTORICAL_START to as_of using the same deterministic seed
    as seed_historical.py. This gives price continuity with stored history.
    """
    cfg = TICKER_CONFIG[ticker]
    ticker_seed = sum(ord(c) for c in ticker)
    days_elapsed = (as_of - HISTORICAL_START).days
    rng = random.Random(ticker_seed + days_elapsed)
    daily_vol = cfg["base_vol"] / math.sqrt(252)
    price = cfg["price"]
    for _ in range(days_elapsed):
        price *= math.exp(rng.gauss(0, daily_vol))
    return round(price, 2)


def _simulate_intraday_price(ticker: str, base_price: float, as_of: date, interval_number: int) -> float:
    """
    Small GBM step per 15-minute interval within the trading day.
    interval_number: 0 = 9:30, 1 = 9:45, 2 = 10:00, …
    Deterministic given (ticker, date, interval) so reruns are idempotent.
    """
    cfg = TICKER_CONFIG[ticker]
    ticker_seed = sum(ord(c) for c in ticker)
    days_elapsed = (as_of - HISTORICAL_START).days
    rng = random.Random(ticker_seed + days_elapsed * 10_000 + interval_number)
    # Scale annual vol to a 15-minute window
    interval_vol = cfg["base_vol"] / math.sqrt(252) * math.sqrt(POLL_INTERVAL_MINUTES / TRADING_MINUTES)
    return round(base_price * math.exp(rng.gauss(0, interval_vol)), 2)


# Time / interval utilities
def _expiry_end_str(quote_date: date, months: int) -> str:
    import calendar
    year, month = quote_date.year, quote_date.month + months
    while month > 12:
        month -= 12
        year += 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(quote_date.day, last_day)).isoformat()


def _current_interval(now: datetime) -> tuple[datetime, int]:
    """
    Round now DOWN to the nearest POLL_INTERVAL_MINUTES boundary since market open.
    Returns (interval_datetime, interval_number).
    """
    open_dt = now.replace(hour=MARKET_OPEN.hour, minute=MARKET_OPEN.minute, second=0, microsecond=0)
    elapsed_min = int((now - open_dt).total_seconds() // 60)
    slot_min = (elapsed_min // POLL_INTERVAL_MINUTES) * POLL_INTERVAL_MINUTES
    return open_dt + timedelta(minutes=slot_min), slot_min // POLL_INTERVAL_MINUTES


def _is_market_hours(now: datetime) -> bool:
    return now.weekday() < 5 and MARKET_OPEN <= now.time() < MARKET_CLOSE


def _seconds_to_next_open(now: datetime) -> int:
    """Seconds until the next market open (same day if still upcoming, else next weekday)."""
    today_open = now.replace(hour=MARKET_OPEN.hour, minute=MARKET_OPEN.minute, second=0, microsecond=0)
    if now.weekday() < 5 and now < today_open:
        return max(1, int((today_open - now).total_seconds()))
    days_ahead = 1
    while True:
        candidate = now + timedelta(days=days_ahead)
        if candidate.weekday() < 5:
            next_open = candidate.replace(
                hour=MARKET_OPEN.hour, minute=MARKET_OPEN.minute, second=0, microsecond=0
            )
            return max(1, int((next_open - now).total_seconds()))
        days_ahead += 1


# Core poll — generate one interval's worth of quotes for all tickers
def _poll_once(now: datetime, interval_dt: datetime, interval_number: int) -> int:
    today = now.date()
    snapshot_ts = interval_dt.isoformat()
    total = 0

    with SessionLocal() as session:
        for ticker in TICKER_CONFIG:
            base_price = _simulate_base_price(ticker, today)
            live_price = _simulate_intraday_price(ticker, base_price, today, interval_number)

            raw = get_synthetic_chain(
                ticker,
                today.isoformat(),
                _expiry_end_str(today, FORWARD_MONTHS),
                as_of=today,
                underlying_price_override=live_price,
                snapshot_timestamp=snapshot_ts,
            )

            records = validate_quotes(normalize_quotes(raw))
            if not records:
                continue

            rows = [
                {
                    "option_symbol": r["option_symbol"],
                    "underlying":    r["underlying"],
                    "timestamp":     datetime.fromisoformat(r["timestamp"]),
                    "expiration":    date.fromisoformat(r["expiration"]),
                    "option_type":   r["option_type"],
                    "strike":        r["strike"],
                    "underlying_price": r["underlying_price"],
                    "bid":           r["bid"],
                    "ask":           r["ask"],
                    "mid_price":     r["mid_price"],
                    "implied_volatility": r["implied_volatility"],
                    "delta":         r["delta"],
                    "volume":        r["volume"],
                    "open_interest": r["open_interest"],
                    "theoretical_price": r["theoretical_price"],
                }
                for r in records
            ]

            stmt = insert(OptionQuote).values(rows).on_conflict_do_nothing(
                index_elements=["option_symbol", "timestamp"]
            )
            session.execute(stmt)
            total += len(rows)

        session.commit()

    return total


# Main loop
def run() -> None:
    print("FQE Live Market Simulator")
    print(f"Interval: {POLL_INTERVAL_MINUTES} min  |  Tickers: {len(TICKER_CONFIG)}")
    print("Press Ctrl+C to stop.\n")

    seen: set[str] = set()

    while True:
        now = datetime.now(EASTERN)

        if not _is_market_hours(now):
            wait = _seconds_to_next_open(now)
            h, m = wait // 3600, (wait % 3600) // 60
            print(f"[{now.strftime('%H:%M ET')}] Market closed — next open in {h}h {m}m")
            _time.sleep(min(wait, 300))
            continue

        interval_dt, interval_number = _current_interval(now)
        key = interval_dt.isoformat()

        if key not in seen:
            inserted = _poll_once(now, interval_dt, interval_number)
            seen.add(key)
            print(f"[{interval_dt.strftime('%H:%M ET')}] {inserted:,} contracts  ({len(TICKER_CONFIG)} tickers)")

        # Sleep until the start of the next interval
        next_dt = interval_dt + timedelta(minutes=POLL_INTERVAL_MINUTES)
        sleep_sec = max(1, int((next_dt - datetime.now(EASTERN)).total_seconds()))
        _time.sleep(sleep_sec)


if __name__ == "__main__":
    run()