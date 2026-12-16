from __future__ import annotations

import asyncio
import logging

import httpx

from priceetl.errors import FetchError

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class Fetcher:
    """Thin wrapper over an httpx client: retries with exponential backoff.

    Retries network errors and transient HTTP statuses (429/5xx).
    Other client errors (404, 403...) are raised immediately: retrying them is pointless.
    """

    def __init__(self, client: httpx.AsyncClient, retries: int = 3, backoff: float = 1.0):
        self.client = client
        self.retries = retries
        self.backoff = backoff

    async def get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                resp = await self.client.get(url, params=params)
                if resp.status_code in RETRYABLE_STATUS:
                    raise httpx.HTTPStatusError(
                        f"retryable status {resp.status_code}", request=resp.request, response=resp
                    )
                resp.raise_for_status()
                return resp
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code not in RETRYABLE_STATUS:
                    raise
                last_exc = exc
            except httpx.TransportError as exc:
                last_exc = exc

            if attempt < self.retries:
                delay = self.backoff * 2**attempt
                log.warning(
                    "retrying url=%s attempt=%d delay=%.1fs reason=%s",
                    url, attempt + 1, delay, last_exc,
                )
                await asyncio.sleep(delay)
        raise FetchError(f"giving up on {url} after {self.retries + 1} attempts") from last_exc
