from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings. Defaults can be overridden with environment variables."""

    base_url: str = "https://books.toscrape.com/"
    fx_api_url: str = "https://api.frankfurter.dev/v1"
    database_url: str = "sqlite:///data/books.db"
    max_pages: int = 50
    concurrency: int = 5
    request_timeout: float = 20.0
    retries: int = 3
    backoff_seconds: float = 1.0
    min_rows: int = 100
    max_reject_rate: float = 0.05
    fetch_details: bool = False
    user_agent: str = "price-etl-portfolio/0.1 (educational project)"

    @property
    def start_url(self) -> str:
        return self.base_url.rstrip("/") + "/catalogue/page-1.html"

    @classmethod
    def from_env(cls) -> Settings:
        d = cls()
        return cls(
            base_url=os.getenv("BASE_URL", d.base_url),
            fx_api_url=os.getenv("FX_API_URL", d.fx_api_url),
            database_url=os.getenv("DATABASE_URL", d.database_url),
            max_pages=int(os.getenv("MAX_PAGES", d.max_pages)),
            concurrency=int(os.getenv("CONCURRENCY", d.concurrency)),
            request_timeout=float(os.getenv("REQUEST_TIMEOUT", d.request_timeout)),
            retries=int(os.getenv("RETRIES", d.retries)),
            backoff_seconds=float(os.getenv("BACKOFF_SECONDS", d.backoff_seconds)),
            min_rows=int(os.getenv("MIN_ROWS", d.min_rows)),
            max_reject_rate=float(os.getenv("MAX_REJECT_RATE", d.max_reject_rate)),
            fetch_details=os.getenv("FETCH_DETAILS", "false").lower() in {"1", "true", "yes"},
            user_agent=os.getenv("USER_AGENT", d.user_agent),
        )
