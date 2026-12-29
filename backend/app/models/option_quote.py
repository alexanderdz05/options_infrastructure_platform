# SQLAlchemy to describe the table, the 16 columns (including id) and constraints

from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

# Defines the OptionQuote database table using SQLAlchemy. This is the single table used in the entire app. Every row is one options contract with 15 fields defined below.
class OptionQuote(Base):
    __tablename__ = "option_quotes"

    # Database-only identifier
    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    # Option contract information
    option_symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    underlying: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expiration: Mapped[date] = mapped_column(Date, nullable=False)
    option_type: Mapped[str] = mapped_column(String(4), nullable=False)
    strike: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)

    # Market data
    underlying_price: Mapped[Decimal] = mapped_column(
        Numeric(16, 4), nullable=False
    )
    bid: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    ask: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    mid_price: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Other quote information
    implied_volatility: Mapped[float] = mapped_column(Float, nullable=False)
    delta: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    open_interest: Mapped[int] = mapped_column(Integer, nullable=False)

    # Optional future Black-Scholes price
    theoretical_price: Mapped[Decimal | None] = mapped_column(
        Numeric(16, 2), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "option_symbol", "timestamp",
            name="uq_option_quotes_symbol_timestamp"
        ),
        CheckConstraint(
            "option_type IN ('call', 'put')",
            name="ck_option_quotes_type"
        ),
        CheckConstraint("strike > 0", name="ck_option_quotes_strike"),
        CheckConstraint(
            "underlying_price > 0",
            name="ck_option_quotes_underlying_price"
        ),
        CheckConstraint(
            "bid >= 0 AND ask >= 0 AND bid <= ask",
            name="ck_option_quotes_bid_ask"
        ),
        CheckConstraint(
            "mid_price BETWEEN bid AND ask",
            name="ck_option_quotes_mid_price"
        ),
        CheckConstraint(
            "implied_volatility > 0",
            name="ck_option_quotes_iv"
        ),
        CheckConstraint(
            "delta BETWEEN -1 AND 1",
            name="ck_option_quotes_delta"
        ),
        CheckConstraint(
            "volume >= 0 AND open_interest >= 0",
            name="ck_option_quotes_activity"
        ),
        Index("ix_option_quotes_underlying_timestamp", "underlying", "timestamp"),
        Index("ix_option_quotes_expiration", "expiration"),
    )