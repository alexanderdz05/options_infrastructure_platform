import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Centralizes any app-wide settings/constraints. Currently minimal implementation - the main config lives in database.py and env vars

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Settings(BaseSettings):
    postgres_password: str = os.environ.get("POSTGRES_PASSWORD", "")
    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str = "fqe_options"
    db_user: str = "fqe"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()