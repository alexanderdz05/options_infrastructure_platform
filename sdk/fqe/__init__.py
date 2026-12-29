"""
fqe — Python SDK for the FQE Options Data Platform.

Quick start:
    from fqe import FQEClient

    client = FQEClient()                      # local dev
    # client = FQEClient("https://...")       # production

    # Historical query
    quotes = client.get_options("SPY", start_date="2026-08-01", option_type="call")

    # Latest live snapshot
    live = client.get_latest("SPY")

    # Stream new quotes as they arrive
    client.stream(["SPY", "QQQ"], on_quote=lambda qs: print(len(qs), "new quotes"))
"""

# Researchers can write: from fqe import FQEClient
from .client import FQEClient
from .exceptions import FQEError

__all__ = ["FQEClient", "FQEError"]
__version__ = "0.1.0"