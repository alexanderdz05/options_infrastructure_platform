# Have all the tests and methods execute here and print locally to make sure everything works. 

import pytest

from app.providers.normalize import normalize_quotes, validate_quotes

SYMBOL = 'SPY261120P00625000'
EXPECTED = {
    'option_symbol': SYMBOL,
    'underlying': 'SPY',
    'timestamp': '2026-11-16T14:50:00-05:00',
    'expiration': '2026-11-20',
    'option_type': 'put',
    'strike': 625.0,
    'underlying_price': 735.0,
    'bid': 10.23,
    'ask': 11.31,
    'mid_price': 10.77,
    'implied_volatility': 0.35,
    'delta': -0.051,
    'volume': 321,
    'open_interest': 1592,
    'theoretical_price': None,
}


@pytest.fixture
def raw_quote():
    return {
        'iv': 0.35, 'underlying_price': 735.0,
        'bid': 10.233461110561267, 'ask': 11.31066754325193,
        'delta': -0.05102040816326525, 'volume': 321,
        'open_interest': 1592, 'timestamp': EXPECTED['timestamp'],
    }


def test_valid_quote(raw_quote):
    original = raw_quote.copy()
    result = normalize_quotes({SYMBOL: raw_quote})
    assert len(result) == 1
    assert len(result[0]) == 15
    assert result == [EXPECTED]
    for key in ('strike', 'underlying_price', 'bid', 'ask', 'mid_price',
                'implied_volatility', 'delta'):
        assert type(result[0][key]) is float, key
    for key in ('volume', 'open_interest'):
        assert type(result[0][key]) is int, key
    assert raw_quote == original
    assert validate_quotes(result) == [EXPECTED]


def test_invalid_quotes():
    invalid_values = [
        ('bid', -1.0), ('ask', -1.0), ('bid', 12.0),
        ('option_type', 'unknown'), ('strike', 0.0), ('underlying_price', -1.0),
        ('implied_volatility', 0.0), ('volume', -1), ('open_interest', -1),
        ('delta', -1.1), ('delta', 1.1),
        ('timestamp', 'invalid'), ('timestamp', '2026-11-16T14:50:00'),
        ('expiration', '2026-02-30'), ('expiration', '2026-11-15'),
        ('expiration', '2026-11-2'), ('bid', '10.23'), ('ask', None),
        ('implied_volatility', float('nan')), ('ask', float('inf')),
        ('volume', 1.5),
    ]
    for field, value in invalid_values:
        invalid = {**EXPECTED, field: value}
        assert validate_quotes([invalid, EXPECTED.copy()]) == [EXPECTED], (field, value)

    for field in EXPECTED:
        invalid = EXPECTED.copy()
        del invalid[field]
        assert validate_quotes([invalid, EXPECTED.copy()]) == [EXPECTED], field


def test_malformed_raw_quotes(raw_quote):
    for bad_quote in ({}, None, {'bid': 'bad'}):
        result = normalize_quotes({'SPY261120C00625000': bad_quote, SYMBOL: raw_quote})
        assert result == [EXPECTED], bad_quote
    assert normalize_quotes({'bad': raw_quote, SYMBOL: raw_quote}) == [EXPECTED]
    assert normalize_quotes({}) == []
    assert validate_quotes([]) == []