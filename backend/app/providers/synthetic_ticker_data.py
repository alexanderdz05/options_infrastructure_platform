# Config dict mapping each of the 20 tickers to its baseline price and vol. Every ticker has their own start price and volatility. 

TICKER_CONFIG = {
    "SPY": {"price": 735.0, "base_vol": 0.15},
    "QQQ": {"price": 680.0, "base_vol": 0.20},
    "IWM": {"price": 275.0, "base_vol": 0.22},
    "AAPL": {"price": 345.0, "base_vol": 0.25},
    "MSFT": {"price": 545.0, "base_vol": 0.23},
    "GOOGL": {"price": 285.0, "base_vol": 0.26},
    "AMZN": {"price": 260.0, "base_vol": 0.30},
    "META": {"price": 645.0, "base_vol": 0.35},
    "NVDA": {"price": 175.0, "base_vol": 0.45},
    "TSLA": {"price": 380.0, "base_vol": 0.55},
    "AMD": {"price": 510.0, "base_vol": 0.50},
    "NFLX": {"price": 65.0, "base_vol": 0.38},
    "JPM": {"price": 335.0, "base_vol": 0.21},
    "BAC": {"price": 50.0, "base_vol": 0.24},
    "GS": {"price": 870.0, "base_vol": 0.25},
    "XLF": {"price": 60.0, "base_vol": 0.17},
    "GLD": {"price": 375.0, "base_vol": 0.14},
    "TLT": {"price": 80.0, "base_vol": 0.16},
    "PLTR": {"price": 170.0, "base_vol": 0.52},
    "INTC": {"price": 35.0, "base_vol": 0.35},
}