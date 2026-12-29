import csv
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

# Goal: Convert the raw output from get_synthetic_chain() into a consistent data format that we later store in PostgreSQL and return through FastAPI. This is the last step before the data hits the DB.

REQUIRED_FIELDS = [
    "option_symbol",
    "underlying",
    "timestamp",
    "expiration",
    "option_type",
    "strike",
    "underlying_price",
    "bid",
    "ask",
    "mid_price",
    "implied_volatility",
    "delta",
    "volume",
    "open_interest",
    "theoretical_price",
]


# Function 1: parses symbol - Return underlying, expiration, option_type, strike.
def parse_symbol(symbol: str) -> dict:
    if not symbol or len(symbol) < 15:
        raise ValueError(f"Symbol too short to be valid: {symbol!r}")

    underlying = symbol[:-15]
    expiration_raw = symbol[-15:-9]
    option_type_raw = symbol[-9]
    strike_raw = symbol[-8:]

    if not underlying:
        raise ValueError(f"Could not extract ticker from symbol: {symbol!r}")

    if option_type_raw == "C":
        option_type = "call"
    elif option_type_raw == "P":
        option_type = "put"
    else:
        raise ValueError(f"Invalid option type character {option_type_raw!r} in symbol: {symbol!r}")

    expiration = datetime.strptime(expiration_raw, "%y%m%d").date().isoformat()
    strike = int(strike_raw) / 1000

    return {
        "underlying": underlying,
        "expiration": expiration,
        "option_type": option_type,
        "strike": strike
    }

# Function 2: Takes the full dict from get_synthetic_chain, returns a list of records we need. 
def normalize_quotes(raw_quotes: dict) -> list[dict]:
    normalized = []

    for symbol in raw_quotes.keys():
        try:
            quote = raw_quotes[symbol]
            parsed = parse_symbol(symbol)
            bid = round(quote['bid'], 2)
            ask = round(quote['ask'], 2)
            fields = {
                "option_symbol": symbol,
                "underlying": parsed['underlying'],
                "timestamp": quote['timestamp'],
                "expiration": parsed['expiration'],
                "option_type": parsed['option_type'],
                "strike": parsed['strike'],
                "underlying_price": quote['underlying_price'],
                "bid": bid,
                "ask": ask,
                "mid_price": round((bid + ask) / 2, 2),
                "implied_volatility": quote['iv'],
                "delta": round(quote['delta'], 3),
                "volume": quote['volume'],
                "open_interest": quote['open_interest'],
                "theoretical_price": None
            }
            normalized.append(fields)
        except Exception as error:
            print(f"Skipped malformed quote: {symbol} — {type(error).__name__}: {error}")

    return normalized


# Function 3: Filters out bad records and prints a warning for each one dropped
def validate_quotes(records: list[dict]) -> list[dict]:
    import math as _math
    valid_records = []
    eastern = ZoneInfo("America/New_York")

    for record in records:
        sym = record.get("option_symbol", "?")
        try:
            missing = set(REQUIRED_FIELDS) - record.keys()
            if missing:
                print(f"Skipped {sym}: missing fields {missing}")
                continue

            for field in ("bid", "ask", "mid_price", "strike", "underlying_price", "implied_volatility", "delta"):
                val = record[field]
                if not isinstance(val, (int, float)):
                    raise TypeError(f"{field} must be numeric, got {type(val).__name__}")
                if not _math.isfinite(val):
                    raise ValueError(f"{field} is not finite: {val}")

            if not isinstance(record["volume"], int) or not isinstance(record["open_interest"], int):
                print(f"Skipped {sym}: volume and open_interest must be integers")
                continue

            if record["bid"] < 0 or record["ask"] < 0:
                print(f"Skipped {sym}: negative bid or ask")
                continue

            if record["bid"] > record["ask"]:
                print(f"Skipped {sym}: bid exceeds ask")
                continue

            if record["option_type"] not in ("call", "put"):
                print(f"Skipped {sym}: invalid option_type {record['option_type']!r}")
                continue

            if record["strike"] <= 0 or record["underlying_price"] <= 0:
                print(f"Skipped {sym}: strike and underlying_price must be positive")
                continue

            if record["implied_volatility"] <= 0:
                print(f"Skipped {sym}: implied_volatility must be positive")
                continue

            if record["volume"] < 0 or record["open_interest"] < 0:
                print(f"Skipped {sym}: negative volume or open_interest")
                continue

            if not -1 <= record["delta"] <= 1:
                print(f"Skipped {sym}: delta {record['delta']} outside [-1, 1]")
                continue

            timestamp = datetime.fromisoformat(record["timestamp"])
            if timestamp.tzinfo is None:
                print(f"Skipped {sym}: timestamp has no timezone info")
                continue

            quote_date = timestamp.astimezone(eastern).date()
            expiration = datetime.strptime(record["expiration"], "%Y-%m-%d").date()
            if expiration < quote_date:
                print(f"Skipped {sym}: expiration {expiration} is before quote date {quote_date}")
                continue

            valid_records.append(record)

        except Exception as error:
            print(f"Skipped {sym}: {type(error).__name__}: {error}")

    return valid_records


# Function 4: write to CSV using Python's built-in csv module
def to_csv(records: list[dict], filepath: str):

    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=REQUIRED_FIELDS)

        writer.writeheader()
        writer.writerows(records)


# Test Block (used for local testing, not prod)
if __name__ == "__main__":
    from synthetic_provider import get_synthetic_chain
    raw = get_synthetic_chain("SPY", "2026-11-01", "2026-12-31")
    records = normalize_quotes(raw)
    clean = validate_quotes(records)
    print(f"Generated {len(clean)} valid records")
    print(clean[:3]) # Quick look 
    output_path = Path(__file__).resolve().parents[2] / "data" / "sample_quotes.csv"
    to_csv(clean, str(output_path))
    print("CSV written.")