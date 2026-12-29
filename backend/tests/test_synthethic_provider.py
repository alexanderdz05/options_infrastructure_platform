# Have all the tests and methods execute here and print locally to make sure everything works. 

import math
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.providers.synthetic_ticker_data import TICKER_CONFIG
from app.providers.synthetic_provider import get_synthetic_chain


ET = ZoneInfo("America/New_York")

today = datetime.now(ET).date()

EXPIRY_START = today.isoformat()
EXPIRY_END = (today + timedelta(days=120)).isoformat()


def generate_sample(ticker):
    return get_synthetic_chain(ticker, EXPIRY_START, EXPIRY_END)


@pytest.fixture(scope='module')
def chain():
    result = generate_sample('SPY')
    assert result, 'Generator returned no contracts'
    return result


def test_occ_symbols(chain):
    for symbol in chain:
        match = re.fullmatch(r'([A-Z0-9.]+)([0-9]{6})([CP])([0-9]{8})', symbol)
        assert match, symbol
        root, expiry, _, strike = match.groups()
        assert root == 'SPY'
        datetime.strptime(expiry, '%y%m%d')
        assert int(strike) > 0


def test_call_put_pairs(chain):
    calls = {s[:-9] + s[-8:] for s in chain if s[-9] == 'C'}
    puts = {s[:-9] + s[-8:] for s in chain if s[-9] == 'P'}
    assert calls and puts
    assert calls == puts
    assert len(chain) == 2 * len(calls)


def test_bid_ask(chain):
    for symbol, q in chain.items():
        assert math.isfinite(q['bid']) and math.isfinite(q['ask']), symbol
        assert 0 <= q['bid'] <= q['ask'], symbol


def test_positive_iv(chain):
    for symbol, q in chain.items():
        assert math.isfinite(q['iv']) and q['iv'] > 0, symbol


def test_delta_ranges(chain):
    for symbol, q in chain.items():
        if symbol[-9] == 'C':
            assert 0 <= q['delta'] <= 1, symbol
        else:
            assert -1 <= q['delta'] <= 0, symbol


def test_expiration_not_before_quote(chain):
    for symbol, q in chain.items():
        timestamp = datetime.fromisoformat(q['timestamp'])
        assert timestamp.utcoffset() is not None
        expiry = datetime.strptime(symbol[-15:-9], '%y%m%d').date()
        assert expiry >= timestamp.astimezone(ET).date(), symbol
        assert date.fromisoformat(EXPIRY_START) <= expiry <= date.fromisoformat(EXPIRY_END)



def test_supported_ticker_count():
    assert len(TICKER_CONFIG) == 20


@pytest.mark.parametrize('ticker', sorted(TICKER_CONFIG))
def test_supported_ticker(ticker):
    result = generate_sample(ticker)
    assert result, ticker
    for symbol, q in result.items():
        assert symbol[:-15] == ticker
        assert q['underlying_price'] == TICKER_CONFIG[ticker]['price']
        assert 0 <= q['bid'] <= q['ask']
        assert q['iv'] > 0