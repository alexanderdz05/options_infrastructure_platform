"""
One-time historical data seeder.

Generates synthetic options quotes for all 20 tickers across ~75 trading days
(Aug 1 - Nov 30, 2026) and inserts them into the option_quotes table. 
"""

import math
import random
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

# Make backend/ importable as the root package
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal, engine
from app.models.option_quote import OptionQuote
from app.providers.normalize import normalize_quotes, validate_quotes
from app.providers.synthetic_provider import get_synthetic_chain
from app.providers.synthetic_ticker_data import TICKER_CONFIG

# One-time setup script. This will generate all historical data from Aug 1 - Nov 30 (2026) using GBM and bulk-inserts everything into PostgreSQL. We ran this once to populate the database.


#Configuration
START_DATE = date(2026, 8, 1)
END_DATE = date(2026, 11, 29)
FORWARD_MONTHS = 4   # generate expirations this many months ahead of each quote date
SNAPSHOT_HOUR = 10   # fixed 10:30 AM ET snapshot time for reproducibility
SNAPSHOT_MINUTE = 30
EASTERN = ZoneInfo("America/New_York")


# Helpers
def trading_days(start: date, end: date) -> list[date]:
    """All weekdays (Mon-Fri) between start and end inclusive."""
    days, current = [], start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def simulate_price(base_price: float, annual_vol: float, days_elapsed: int, ticker_seed: int) -> float:
    """
    Geometric Brownian Motion price simulation.

    Why GBM: real stock prices move multiplicatively (a 1% move from $100 and from
    $200 are different dollar amounts, but the same percentage). GBM captures this.

    Why fixed seed: same script run twice must produce the same prices so that
    (option_symbol, timestamp) pairs are identical and ON CONFLICT catches duplicates.
    """
    rng = random.Random(ticker_seed + days_elapsed)
    daily_vol = annual_vol / math.sqrt(252)
    price = base_price
    for _ in range(days_elapsed):
        price *= math.exp(rng.gauss(0, daily_vol))
    return round(price, 2)


def expiry_end_str(quote_date: date, months: int) -> str:
    """Return a date string N months ahead of quote_date."""
    year, month = quote_date.year, quote_date.month + months
    while month > 12:
        month -= 12
        year += 1
    # Clamp to last day of month if needed
    import calendar
    last_day = calendar.monthrange(year, month)[1]
    day = min(quote_date.day, last_day)
    return date(year, month, day).isoformat()


def fixed_snapshot_ts(quote_date: date) -> str:
    """10:30 AM ET on the given trading day — deterministic across reruns."""
    return datetime.combine(quote_date, time(SNAPSHOT_HOUR, SNAPSHOT_MINUTE), tzinfo=EASTERN).isoformat()


# Seeder
def seed() -> None:
    days = trading_days(START_DATE, END_DATE)
    tickers = list(TICKER_CONFIG.keys())

    print(f"Seeding {len(days)} trading days × {len(tickers)} tickers")
    print(f"Date range: {START_DATE} → {END_DATE}")
    print(f"Estimated records: ~{len(days) * len(tickers) * 144:,}\n")

    from sqlalchemy import func, select as sa_select

    with SessionLocal() as session:
        count_before = session.execute(sa_select(func.count()).select_from(OptionQuote)).scalar()

        for day_idx, quote_date in enumerate(days):
            day_generated = 0

            for ticker in tickers:
                cfg = TICKER_CONFIG[ticker]
                days_elapsed = (quote_date - START_DATE).days
                ticker_seed = sum(ord(c) for c in ticker)

                underlying_price = simulate_price(cfg["price"], cfg["base_vol"], days_elapsed, ticker_seed)

                raw = get_synthetic_chain(
                    ticker,
                    quote_date.isoformat(),
                    expiry_end_str(quote_date, FORWARD_MONTHS),
                    as_of=quote_date,
                    underlying_price_override=underlying_price,
                    snapshot_timestamp=fixed_snapshot_ts(quote_date),
                )

                records = normalize_quotes(raw)
                clean = validate_quotes(records)

                if not clean:
                    continue

                rows = [
                    {
                        "option_symbol": r["option_symbol"],
                        "underlying": r["underlying"],
                        "timestamp": datetime.fromisoformat(r["timestamp"]),
                        "expiration": date.fromisoformat(r["expiration"]),
                        "option_type": r["option_type"],
                        "strike": r["strike"],
                        "underlying_price": r["underlying_price"],
                        "bid": r["bid"],
                        "ask": r["ask"],
                        "mid_price": r["mid_price"],
                        "implied_volatility": r["implied_volatility"],
                        "delta": r["delta"],
                        "volume": r["volume"],
                        "open_interest": r["open_interest"],
                        "theoretical_price": r["theoretical_price"],
                    }
                    for r in clean
                ]

                stmt = insert(OptionQuote).values(rows)
                stmt = stmt.on_conflict_do_nothing(index_elements=["option_symbol", "timestamp"])
                session.execute(stmt)
                day_generated += len(rows)

            session.commit()

            if day_idx % 10 == 0 or day_idx == len(days) - 1:
                print(f"  [{day_idx + 1:3}/{len(days)}] {quote_date}  generated={day_generated}")

        count_after = session.execute(sa_select(func.count()).select_from(OptionQuote)).scalar()

    print(f"\nDone.")
    print(f"  Records before : {count_before:,}")
    print(f"  Records after  : {count_after:,}")
    print(f"  New rows added : {count_after - count_before:,}  (0 = all duplicates, safe to rerun)")


if __name__ == "__main__":
    seed()