"""Settings, read from environment variables and the .env file in the working directory.

Every name here matches a line in .env.example; matching ignores case
(POSTGRES_PASSWORD -> postgres_password).
Passwords are SecretStr so they never show up in a printed Settings object or a traceback.
"""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Admin account of the Postgres container. Only the data loader uses it.
    # 127.0.0.1, not "localhost": localhost tries IPv6 (::1) first, but the container listens on IPv4 only,
    # which cost ~2 s per new connection on Windows.
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 55432
    postgres_db: str = "t2s"
    postgres_user: str = "postgres"
    postgres_password: SecretStr

    # Read-only account. Everything that runs generated SQL uses this one.
    reader_user: str = "t2s_reader"
    reader_password: SecretStr
    reader_statement_timeout_ms: int = 5000

    # Where the downloaded Olist CSVs live (gitignored).
    data_dir: Path = Path("data/raw")
