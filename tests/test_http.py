from __future__ import annotations

import asyncio

import httpx
import pytest

from priceetl.errors import FetchError
from priceetl.http import Fetcher


def run_with(handler, retries=2):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await Fetcher(client, retries=retries, backoff=0.0).get("https://x.example/a")

    return asyncio.run(go())


def test_retries_transient_errors_then_succeeds():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(503) if len(calls) < 3 else httpx.Response(200, text="ok")

    assert run_with(handler).text == "ok"
    assert len(calls) == 3


def test_does_not_retry_client_errors():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(404)

    with pytest.raises(httpx.HTTPStatusError):
        run_with(handler)
    assert len(calls) == 1


def test_retries_network_errors():
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectError("boom", request=request)
        return httpx.Response(200, text="ok")

    assert run_with(handler).text == "ok"
    assert len(calls) == 2


def test_gives_up_after_all_retries():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(500)

    with pytest.raises(FetchError):
        run_with(handler, retries=2)
    assert len(calls) == 3  # first attempt + 2 retries
