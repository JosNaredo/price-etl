from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from priceetl.config import Settings

FIXTURES = Path(__file__).parent / "fixtures"

PAGES = {
    "/catalogue/page-1.html": "listing_page1.html",
    "/catalogue/page-2.html": "listing_page2.html",
    "/catalogue/a-light-in-the-attic_1000/index.html": "detail_page.html",
}


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class FakeSite:
    """In-memory stand-in for the website and the FX API: tests never touch the network."""

    def __init__(self) -> None:
        self.requests: list[str] = []
        self.fx_status = 200

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.requests.append(path)
        if path == "/v1/latest":
            if self.fx_status != 200:
                return httpx.Response(self.fx_status)
            return httpx.Response(200, text=fixture_text("fx.json"))
        if path in PAGES:
            return httpx.Response(
                200, text=fixture_text(PAGES[path]),
                headers={"content-type": "text/html; charset=utf-8"},
            )
        return httpx.Response(404)

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self.handler))


@pytest.fixture
def site() -> FakeSite:
    return FakeSite()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        base_url="https://books.example/",
        fx_api_url="https://fx.example/v1",
        max_pages=10,
        backoff_seconds=0.0,
        retries=2,
        min_rows=3,
        max_reject_rate=0.25,
    )
