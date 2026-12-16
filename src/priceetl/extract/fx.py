from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from priceetl.http import Fetcher


@dataclass(frozen=True)
class FxRate:
    base: str
    target: str
    rate: Decimal
    as_of: date


async def fetch_fx_rate(
    fetcher: Fetcher, api_url: str, base: str = "GBP", target: str = "MXN"
) -> FxRate:
    """Latest exchange rate from the Frankfurter API (free, no API key)."""
    resp = await fetcher.get(
        f"{api_url.rstrip('/')}/latest", params={"base": base, "symbols": target}
    )
    data = resp.json()
    return FxRate(
        base=base,
        target=target,
        rate=Decimal(str(data["rates"][target])),
        as_of=date.fromisoformat(data["date"]),
    )
