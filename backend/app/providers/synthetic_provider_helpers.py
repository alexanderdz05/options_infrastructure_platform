
import math
import random
from datetime import datetime, timedelta, time, date
from zoneinfo import ZoneInfo

# This is the math engine used to create options chains.

MAX_VOLUME = 1000
MAX_OPEN_INTEREST = 5000
RISK_FREE_RATE = 0.05

# Normal distribution
def _norm_cdf(x: float) -> float:
    return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0

# Black Scholes for our pricing. 
def _black_scholes(
    underlying_price: float,
    strike: float,
    iv: float,
    days_to_expiry: int,
    option_type: str,
) -> float:
    if days_to_expiry <= 0:
        if option_type == "call":
            return max(0.0, underlying_price - strike)
        return max(0.0, strike - underlying_price)

    T = days_to_expiry / 365.0
    sqrt_T = math.sqrt(T)
    d1 = (math.log(underlying_price / strike) + (RISK_FREE_RATE + 0.5 * iv ** 2) * T) / (iv * sqrt_T)
    d2 = d1 - iv * sqrt_T

    if option_type == "call":
        return max(0.0, underlying_price * _norm_cdf(d1) - strike * math.exp(-RISK_FREE_RATE * T) * _norm_cdf(d2))
    return max(0.0, strike * math.exp(-RISK_FREE_RATE * T) * _norm_cdf(-d2) - underlying_price * _norm_cdf(-d1))

# Calculate the expirations for the options. 
def get_expirations(expiry_start: str, expiry_end: str) -> list:
    third_fridays = []

    start = datetime.strptime(expiry_start, "%Y-%m-%d").date()
    end = datetime.strptime(expiry_end, "%Y-%m-%d").date()

    if end < start:
        return []

    first_day = start.replace(day=1)

    while True:
        days_to_add = (4 - first_day.weekday()) % 7 + 14
        third_friday = first_day + timedelta(days=days_to_add)

        if third_friday > end:
            break

        if third_friday >= start:
            third_fridays.append(third_friday)

        first_day = (
            first_day.replace(day=28) + timedelta(days=4)
        ).replace(day=1)

    return third_fridays

# Get strikes
def get_strikes(underlying_price: float) -> list:
    min_strike = round(underlying_price * .85,2)
    max_strike = round(underlying_price * 1.15,2)

    current_strike = min_strike if min_strike % 5 == 0 else min_strike + (5 - min_strike % 5)
    strikes = [current_strike]

    while current_strike <= max_strike - 5:
        current_strike += 5
        strikes.append(current_strike)

    return strikes

# This is for creating the IV smile. (OTM options get higher IV)
def calculate_iv(
    underlying_price: float,
    strike: float,
    base_vol: float
) -> float:
    distance = abs(strike - underlying_price) / underlying_price
    normalized_distance = min(distance / 0.10, 1.0)

    iv_boost = normalized_distance * .20

    return base_vol + iv_boost


def calculate_option_price(
    underlying_price: float,
    strike: float,
    iv: float,
    expiration: date,
    option_type: str,
    as_of: date = None,
) -> dict:
    if as_of is None:
        as_of = datetime.now(ZoneInfo("America/New_York")).date()

    days_to_expiry = (expiration - as_of).days
    price = _black_scholes(underlying_price, strike, iv, days_to_expiry, option_type)

    if price >= 1.0:
        bid = price * 0.95
        ask = price * 1.05
    else:
        bid = price * 0.85
        ask = price * 1.15

    return {"bid": bid, "ask": ask}

# Calculate delta
def calculate_delta(
    underlying_price: float,
    strike: float,
    option_type: str
) -> float:
    moneyness = (underlying_price - strike) / underlying_price
    delta_call = max(0.02, min(0.98, 0.5 + moneyness * 3))
    if option_type == "call":
        return delta_call
    else:
        return delta_call - 1.0

def calculate_volume_weight(
    underlying_price: float,
    strike: float
) -> float:
    distance = (strike - underlying_price) / underlying_price
    width = .10

    weight = math.exp(-.5 * (distance/width) ** 2)
    return weight

def calculate_activity(
    underlying_price: float,
    strike: float
) -> dict:
    weight = calculate_volume_weight(underlying_price, strike)
    volume = int(weight * MAX_VOLUME * random.uniform(0.8, 1.2))
    open_interest = int(weight * MAX_OPEN_INTEREST * random.uniform(0.8,1.2))
    return {"volume": volume, "open_interest": open_interest}

def generate_timestamp(as_of: date = None) -> str:
    eastern = ZoneInfo("America/New_York")
    quote_date = as_of if as_of is not None else datetime.now(eastern).date()

    market_open = datetime.combine(
        quote_date,
        time(9, 30),
        tzinfo=eastern,
    )

    random_minutes = random.randint(0, 390)
    timestamp = market_open + timedelta(minutes=random_minutes)

    return timestamp.isoformat()


def generate_option_symbol(
    ticker: str,
    expiration: date,
    strike: float,
    option_type: str
) -> str:
    symbol = ticker + expiration.strftime("%y%m%d")
    symbol += "C" if option_type == "call" else "P"
    price_data = int(round(strike * 1000))
    symbol += f"{price_data:08d}"
    return symbol