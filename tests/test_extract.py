from __future__ import annotations

import asyncio

from conftest import fixture_text
from priceetl.extract.books import extract_details, extract_listing, parse_detail, parse_listing
from priceetl.extract.fx import fetch_fx_rate
from priceetl.http import Fetcher


def test_parse_listing_reads_books_and_next_link():
    books, next_url = parse_listing(
        fixture_text("listing_page1.html"), "https://books.example/catalogue/page-1.html"
    )
    assert len(books) == 3
    assert books[0].title == "A Light in the Attic"
    assert books[0].price_text == "£51.77"
    assert books[0].rating_text == "Three"
    assert books[0].url == "https://books.example/catalogue/a-light-in-the-attic_1000/index.html"
    assert "In stock" in books[0].availability_text
    assert next_url == "https://books.example/catalogue/page-2.html"


def test_parse_listing_last_page_has_no_next():
    _, next_url = parse_listing(
        fixture_text("listing_page2.html"), "https://books.example/catalogue/page-2.html"
    )
    assert next_url is None


def test_parse_detail_extracts_category_and_upc():
    detail = parse_detail(fixture_text("detail_page.html"))
    assert detail == {"category": "Poetry", "upc": "a897fe39b1053632"}


def test_extract_listing_follows_pagination(site):
    async def go():
        async with site.client() as client:
            fetcher = Fetcher(client, retries=0)
            return await extract_listing(fetcher, "https://books.example/catalogue/page-1.html", 10)

    books = asyncio.run(go())
    assert len(books) == 5
    assert site.requests == ["/catalogue/page-1.html", "/catalogue/page-2.html"]


def test_extract_listing_respects_max_pages(site):
    async def go():
        async with site.client() as client:
            fetcher = Fetcher(client, retries=0)
            return await extract_listing(fetcher, "https://books.example/catalogue/page-1.html", 1)

    assert len(asyncio.run(go())) == 3


def test_extract_details_skips_failed_pages(site):
    async def go():
        async with site.client() as client:
            fetcher = Fetcher(client, retries=0)
            books = await extract_listing(
                fetcher, "https://books.example/catalogue/page-1.html", 1
            )
            return await extract_details(fetcher, books, concurrency=2)

    details = asyncio.run(go())
    # only one of the three detail pages exists in the fake site; the 404s are skipped
    assert list(details.values()) == [{"category": "Poetry", "upc": "a897fe39b1053632"}]


def test_fetch_fx_rate(site):
    async def go():
        async with site.client() as client:
            return await fetch_fx_rate(Fetcher(client, retries=0), "https://fx.example/v1")

    fx = asyncio.run(go())
    assert str(fx.rate) == "23.5"
    assert fx.base == "GBP" and fx.target == "MXN"
    assert fx.as_of.isoformat() == "2026-11-19"
