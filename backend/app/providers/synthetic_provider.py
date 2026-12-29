from datetime import date as _date

from .synthetic_provider_helpers import (
    calculate_activity,
    calculate_delta,
    calculate_iv,
    calculate_option_price,
    generate_option_symbol,
    generate_timestamp,
    get_expirations,
    get_strikes,
)
from .synthetic_ticker_data import TICKER_CONFIG

# Uses the helpers from synthethic_provider_helpers.py to build a full options chain for a given ticker and date. For each ticker, it generates strikes at +-15% of spot in $5 increements, prices each one with BS-model, and returns a list of raw quote dicts.

def get_synthetic_chain(
    ticker: str,
    expiry_start: str,
    expiry_end: str,
    as_of: _date = None,
    underlying_price_override: float = None,
    snapshot_timestamp: str = None,
) -> dict:
    ticker_data = TICKER_CONFIG[ticker]
    underlying_price = underlying_price_override if underlying_price_override is not None else ticker_data["price"]
    base_vol = ticker_data["base_vol"]

    expirations = get_expirations(expiry_start, expiry_end)
    strikes = get_strikes(underlying_price)
    ts = snapshot_timestamp if snapshot_timestamp is not None else generate_timestamp(as_of=as_of)

    chain = {}

    for expiration in expirations:
        for strike in strikes:
            for option_type in ("call", "put"):
                option_symbol = generate_option_symbol(ticker, expiration, strike, option_type)
                iv = calculate_iv(underlying_price, strike, base_vol)
                spread = calculate_option_price(underlying_price, strike, iv, expiration, option_type, as_of=as_of)
                delta = calculate_delta(underlying_price, strike, option_type)
                activity = calculate_activity(underlying_price, strike)
                chain[option_symbol] = {
                    "iv": iv,
                    "underlying_price": underlying_price,
                    "bid": spread["bid"],
                    "ask": spread["ask"],
                    "delta": delta,
                    "volume": activity["volume"],
                    "open_interest": activity["open_interest"],
                    "timestamp": ts,
                }

    return chain

# Here's a test block (not ran in prod, only locally for testing):
if __name__ == "__main__":
    import json
    result = get_synthetic_chain("SPY", "2026-11-01", "2026-12-31")
    # This shou;d print the first 5 contracts
    sample = dict(list(result.items())[:5])
    print(json.dumps(sample, indent=2))