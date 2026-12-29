from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.option_quote import OptionQuote
from app.schemas.option_quote import OptionQuoteOut, OptionsResponse

# Uses the only GET endoint we have: GET /api/v1/options
# Accepts the query filters, runs a SQL query against the DB, and returns the results.

router = APIRouter()


@router.get("/options", response_model=OptionsResponse)
def get_options(
    underlying: str | None = Query(None, description="Ticker symbol, e.g. SPY"),
    option_type: str | None = Query(None, description="call or put (case-insensitive)"),
    start_date: date | None = Query(None, description="Earliest quote date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="Latest quote date (YYYY-MM-DD)"),
    min_strike: float | None = Query(None, description="Minimum strike price"),
    max_strike: float | None = Query(None, description="Maximum strike price"),
    expiration: date | None = Query(None, description="Exact expiration date (YYYY-MM-DD)"),
    limit: int = Query(100, ge=1, le=1000, description="Max records to return"),
    offset: int = Query(0, ge=0, description="Number of records to skip"),
    db: Session = Depends(get_db),
) -> OptionsResponse:
    stmt = select(OptionQuote)

    if underlying:
        stmt = stmt.where(OptionQuote.underlying == underlying.upper())

    if option_type:
        stmt = stmt.where(OptionQuote.option_type == option_type.lower())

    if start_date:
        stmt = stmt.where(func.date(OptionQuote.timestamp) >= start_date)

    if end_date:
        stmt = stmt.where(func.date(OptionQuote.timestamp) <= end_date)

    if min_strike is not None:
        stmt = stmt.where(OptionQuote.strike >= min_strike)

    if max_strike is not None:
        stmt = stmt.where(OptionQuote.strike <= max_strike)

    if expiration:
        stmt = stmt.where(OptionQuote.expiration == expiration)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.execute(count_stmt).scalar_one()

    rows = db.execute(
        stmt.order_by(OptionQuote.timestamp.desc(), OptionQuote.option_symbol)
        .limit(limit)
        .offset(offset)
    ).scalars().all()

    return OptionsResponse(data=rows, total=total)