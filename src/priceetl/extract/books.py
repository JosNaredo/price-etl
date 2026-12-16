from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from priceetl.errors import FetchError
from priceetl.http import Fetcher

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class RawBook:
    """A book exactly as scraped: nothing parsed or cleaned yet."""

    url: str
    title: str
    price_text: str
    rating_text: str
    availability_text: str


def parse_listing(html: str, page_url: str) -> tuple[list[RawBook], str | None]:
    """Parse one catalogue page. Returns the books and the URL of the next page (if any)."""
    soup = BeautifulSoup(html, "html.parser")
    books: list[RawBook] = []
    for pod in soup.select("article.product_pod"):
        link = pod.select_one("h3 a")
        if link is None:
            continue
        price = pod.select_one("p.price_color")
        rating = pod.select_one("p.star-rating")
        availability = pod.select_one("p.availability")
        classes = rating.get("class", []) if rating else []
        rating_text = next((c for c in classes if c != "star-rating"), "")
        books.append(
            RawBook(
                url=urljoin(page_url, str(link.get("href", ""))),
                title=str(link.get("title") or link.get_text(strip=True)),
                price_text=price.get_text(strip=True) if price else "",
                rating_text=rating_text,
                availability_text=availability.get_text(" ", strip=True) if availability else "",
            )
        )
    nxt = soup.select_one("li.next a")
    next_url = urljoin(page_url, str(nxt["href"])) if nxt and nxt.get("href") else None
    return books, next_url


def parse_detail(html: str) -> dict[str, str | None]:
    """Parse a book detail page: category (from the breadcrumb) and UPC (from the table)."""
    soup = BeautifulSoup(html, "html.parser")
    crumbs = [li.get_text(strip=True) for li in soup.select("ul.breadcrumb li")]
    category = crumbs[2] if len(crumbs) >= 4 else None
    upc = None
    for row in soup.select("table.table-striped tr"):
        th, td = row.find("th"), row.find("td")
        if th and td and th.get_text(strip=True) == "UPC":
            upc = td.get_text(strip=True)
    return {"category": category, "upc": upc}


async def extract_listing(fetcher: Fetcher, start_url: str, max_pages: int) -> list[RawBook]:
    """Follow the 'next' links page by page (pagination is inherently sequential)."""
    books: list[RawBook] = []
    url: str | None = start_url
    pages = 0
    while url and pages < max_pages:
        resp = await fetcher.get(url)
        page_books, url = parse_listing(resp.text, str(resp.url))
        books.extend(page_books)
        pages += 1
        log.info("scraped page=%d books_on_page=%d", pages, len(page_books))
    return books


async def extract_details(
    fetcher: Fetcher, books: list[RawBook], concurrency: int
) -> dict[str, dict[str, str | None]]:
    """Fetch detail pages concurrently, bounded by a semaphore. Failures are skipped, not fatal."""
    semaphore = asyncio.Semaphore(concurrency)

    async def one(book: RawBook) -> tuple[str, dict[str, str | None] | None]:
        async with semaphore:
            try:
                resp = await fetcher.get(book.url)
            except (FetchError, httpx.HTTPError) as exc:
                log.warning("detail page failed url=%s reason=%s", book.url, exc)
                return book.url, None
            return book.url, parse_detail(resp.text)

    results = await asyncio.gather(*(one(b) for b in books))
    return {url: detail for url, detail in results if detail}
