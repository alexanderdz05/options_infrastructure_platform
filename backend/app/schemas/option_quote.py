from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

# Define what API response looks like using Pydantic. Contact layer between backend and frontend

# OptionQuoteOut model controls which fields get sent back to the client and their types. 
class OptionQuoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    option_symbol: str
    underlying: str
    timestamp: datetime
    expiration: date
    option_type: str
    strike: Decimal
    underlying_price: Decimal
    bid: Decimal
    ask: Decimal
    mid_price: Decimal
    implied_volatility: float
    delta: float
    volume: int
    open_interest: int
    theoretical_price: Decimal | None

# Wraps it with { data: [...], total: N }
class OptionsResponse(BaseModel):
    data: list[OptionQuoteOut]
    total: int