# fqe — FQE Options Data SDK

Python client for the FQE Options Data Platform. Query historical options data,
get the latest live snapshot, or stream quotes as they arrive.

## Installation

```bash
# From GitHub (no PyPI release yet)
pip install "git+https://github.com/BaruchFinancialQuantsEngineers-FQE/options-infrastructure-platform.git#subdirectory=sdk"

# With pandas support
pip install "git+https://github.com/BaruchFinancialQuantsEngineers-FQE/options-infrastructure-platform.git#subdirectory=sdk[pandas]"
```

## Quick start

```python
from fqe import FQEClient

# Local development (FastAPI running on port 8000)
client = FQEClient()

# Production
# client = FQEClient("https://fqe-options.onrender.com")
```

## Historical queries

```python
# All SPY calls from August 2026
quotes = client.get_options("SPY", start_date="2026-08-01", option_type="call")
print(len(quotes), "records")

# NVDA puts with strike range, returned as a DataFrame
import pandas as pd
df = client.get_options(
    "NVDA",
    option_type="put",
    min_strike=150,
    max_strike=200,
    as_dataframe=True,
)
print(df[["timestamp", "strike", "bid", "ask", "implied_volatility"]].head())

# All 20 tickers in a date range (auto-paginates — may return hundreds of thousands of rows)
all_data = client.get_options(start_date="2026-09-01", end_date="2026-09-30")
```

## Latest live snapshot

```python
# Most recent 500 records for SPY (live data added by poll_live.py)
live = client.get_latest("SPY")
print(live[0]["timestamp"], live[0]["bid"], live[0]["ask"])

# As a DataFrame
df = client.get_latest("TSLA", option_type="call", limit=100, as_dataframe=True)
```

## Streaming

Stream new quotes as they arrive from the live pipeline. Your callback is called
only when there is genuinely new data since the last poll.

```python
def on_quote(quotes: list[dict]) -> None:
    for q in quotes:
        print(f"{q['underlying']} {q['option_type']} ${q['strike']} | "
              f"bid={q['bid']:.2f} ask={q['ask']:.2f} iv={q['implied_volatility']:.2%}")

# Poll every 60 seconds for new SPY and QQQ quotes
client.stream(["SPY", "QQQ"], on_quote=on_quote, interval=60)
```

The stream blocks until you press Ctrl+C. It tracks a watermark per ticker and
delivers only records that are newer than the last poll — no duplicates.

## Response fields

Each record is a dict with 15 fields:

| Field | Type | Description |
|-------|------|-------------|
| `option_symbol` | str | OCC symbol, e.g. `SPY261121C00625000` |
| `underlying` | str | Ticker, e.g. `SPY` |
| `timestamp` | str | ISO 8601 with timezone, e.g. `2026-11-21T10:30:00-05:00` |
| `expiration` | str | `YYYY-MM-DD` |
| `option_type` | str | `call` or `put` |
| `strike` | str/Decimal | Strike price |
| `underlying_price` | str/Decimal | Spot price at quote time |
| `bid` | str/Decimal | Bid price |
| `ask` | str/Decimal | Ask price |
| `mid_price` | str/Decimal | (bid + ask) / 2 |
| `implied_volatility` | float | Annualized IV |
| `delta` | float | Option delta |
| `volume` | int | Simulated volume |
| `open_interest` | int | Simulated open interest |
| `theoretical_price` | str/None | Black-Scholes theoretical price |