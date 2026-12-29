import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Manages the database connection. Builds the SQLAlchemy engine from either a publicaly hosted database (Supabase in prod) or local docker credential

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
_database_url = os.environ.get("DATABASE_URL")

if _database_url:
    # Normalize postgres:// and postgresql:// to the psycopg3 driver scheme
    for _prefix, _replacement in (
        ("postgres://", "postgresql+psycopg://"),
        ("postgresql://", "postgresql+psycopg://"),
    ):
        if _database_url.startswith(_prefix):
            _database_url = _replacement + _database_url[len(_prefix):]
            break
    engine = create_engine(_database_url)
else:
    _local_url = URL.create(
        drivername="postgresql+psycopg",
        username="fqe",
        password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=5432,
        database="fqe_options",
    )
    engine = create_engine(_local_url)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass

# Gives each request its own DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()